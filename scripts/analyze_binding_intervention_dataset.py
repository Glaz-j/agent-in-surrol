"""Measure actionable learning headroom in audited single-binding continuations."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from scripts import run_binding_intervention_dataset as study
from scripts.run_recovery_refresh_probe_preflight import semantic_trace


def decision_summary(branches, kind):
    """Completion first; a shorter failed continuation is never a saving."""
    if kind not in ('vector3', 'scalar', 'observation'): raise ValueError('reviewed binding kind required')
    expected = {'keep', 'refresh', 'refresh_xy', 'refresh_z'} if kind == 'vector3' else {'keep', 'refresh'}
    rows = {r['operation']: r for r in branches}
    if len(rows) != len(branches) or set(rows) != expected:
        raise ValueError('complete applicable operation coverage required')
    if not all(r['paired_label_valid'] for r in branches):
        return {'usable': False, 'reason': 'invalid_or_unmatched_branch'}
    if any(type(r['success']) is not bool or type(r['remaining_steps']) is not int or r['remaining_steps'] < 0
           or type(r['remaining_queries']) is not int or r['remaining_queries'] < 0 for r in branches):
        raise ValueError('observed continuation outcomes and costs required')
    successful = [r for r in branches if r['success']]
    nondominated = []
    for r in successful:
        if not any(s['remaining_steps'] <= r['remaining_steps'] and s['remaining_queries'] <= r['remaining_queries']
                   and (s['remaining_steps'] < r['remaining_steps'] or s['remaining_queries'] < r['remaining_queries'])
                   for s in successful): nondominated.append(r['operation'])
    proxy = 'refresh_xy' if kind == 'vector3' else 'keep'
    baseline = rows[proxy]
    saving = [r['operation'] for r in successful if baseline['success']
              and r['remaining_steps'] <= .9*baseline['remaining_steps']
              and r['remaining_queries'] <= baseline['remaining_queries']
              and r['remaining_steps'] < baseline['remaining_steps']]
    return {'usable': True, 'successful_operations': sorted(r['operation'] for r in successful),
        'nondominated_successful_operations': sorted(nondominated),
        'any_success': bool(successful), 'no_single_binding_rescue': not bool(successful),
        'xy_proxy_operation': proxy, 'xy_proxy_success': baseline['success'],
        'oracle_completion_headroom_over_xy_proxy': bool(successful) and not baseline['success'],
        'ten_percent_remaining_step_saving_over_xy_proxy': sorted(saving),
        'refresh_helps_keep': rows['refresh']['success'] and not rows['keep']['success'],
        'refresh_harms_keep': rows['keep']['success'] and not rows['refresh']['success']}


def compare_fixed_episode(result, baseline):
    for row in (result, baseline):
        if type(row['success']) is not bool or any(type(row[k]) is not int or row[k] < 0
                for k in ('env_steps', 'public_state_queries')):
            raise ValueError('complete episode outcomes and costs required')
    joint_success = result['success'] and baseline['success']
    saves_steps = (joint_success and result['env_steps'] < baseline['env_steps']
        and result['env_steps'] <= .9*baseline['env_steps']
        and result['public_state_queries'] <= baseline['public_state_queries'])
    saves_queries = (joint_success and result['public_state_queries'] < baseline['public_state_queries']
        and result['public_state_queries'] <= .9*baseline['public_state_queries']
        and result['env_steps'] <= baseline['env_steps'])
    return {'success': result['success'], 'steps': result['env_steps'], 'queries': result['public_state_queries'],
        'completion_gain_over_fixed_xy': result['success'] and not baseline['success'],
        'completion_regression_vs_fixed_xy': baseline['success'] and not result['success'],
        'ten_percent_episode_cost_saving': bool(saves_steps or saves_queries)}


def analyze(root, proof):
    m = study.verify(root); audit = verify_seal(read(proof))
    if not (audit['complete_accounting'] and audit['manifest_sha256'] == m['sha256']
            and audit['terminal_sha256'] == sha(root/'results.json') and audit['auditor_sha256'] == sha(study.__file__)):
        raise ValueError('complete current dataset audit required')
    for relative, expected in audit['raw_inputs'].items():
        if sha(root/relative) != expected: raise ValueError('audited dataset evidence changed')
    groups = {g['case']: g for g in audit['groups']}
    if set(groups) != {c['id'] for c in m['cases']}: raise ValueError('allocation coverage differs')
    fixed_proof = verify_seal(read(study.PROOF))
    if not fixed_proof['complete_valid'] or not fixed_proof['comparison_valid']:
        raise ValueError('complete fixed-controller comparison required')
    fixed = {}
    for cid in {c['reference_case'] for c in m['cases']}:
        directory = study.SOURCE/'xy'/cid
        result = read(directory/'result.json')
        for relative, expected in result['evidence_sha256'].items():
            if sha(directory/relative) != expected: raise ValueError('fixed xy evidence changed')
        if fixed_proof['raw_inputs'][f'xy/{cid}/result.json'] != sha(directory/'result.json'):
            raise ValueError('fixed xy outcome changed')
        fixed[cid] = result
    output = []; training = []
    for c in m['cases']:
        group = groups[c['id']]; allocation = c['allocation']; kind = allocation['kind']
        if group['input'] != allocation['input'] or group['binding_index'] != allocation['binding_index']:
            raise ValueError('canonical learning input differs from paired allocation')
        summary = decision_summary(group['branches'], kind)
        entry = {'case': c['id'], 'reference_case': c['reference_case'], 'kind': kind,
                 'binding_index': allocation['binding_index'], 'summary': summary}
        if summary['usable']:
            classes = {}; branch_labels = []; competition = []
            baseline = fixed[c['reference_case']]
            for branch in group['branches']:
                directory = root/branch['operation']/c['id']; result = read(directory/'result.json')
                if (branch['success'] != result['success']
                        or branch['remaining_steps'] != result['env_steps']-allocation['step']
                        or branch['remaining_queries'] != result['public_state_queries']-allocation['prefix_queries']):
                    raise ValueError('training label differs from actual continuation')
                payload = {'actions': read(directory/'actions.json'), 'trace': semantic_trace(directory),
                           'final_state': read(directory/'final_state.json'),
                           **{k: result[k] for k in ('success', 'env_steps', 'public_state_queries')}}
                classes.setdefault(digest(payload), []).append(branch['operation'])
                branch_labels.append({k: branch[k] for k in ('operation', 'success', 'remaining_steps', 'remaining_queries')})
                competition.append({'operation': branch['operation'], **compare_fixed_episode(result, baseline)})
            entry['behavior_classes'] = list(classes.values())
            entry['distinct_behavior_count'] = len(classes)
            entry['fixed_xy_reference'] = {k: baseline[k] for k in ('success', 'env_steps', 'public_state_queries')}
            entry['fixed_xy_comparisons'] = competition
            training.append({'input': group['input'], 'binding_index': group['binding_index'],
                             'outcomes': branch_labels})
        output.append(entry)
    usable = [r for r in output if r['summary']['usable']]
    gains = [r['case'] for r in usable if r['summary']['oracle_completion_headroom_over_xy_proxy']]
    savings = [r['case'] for r in usable if r['summary']['ten_percent_remaining_step_saving_over_xy_proxy']]
    full_opportunities = [{'case': r['case'], 'reference_case': r['reference_case'], 'operation': b['operation'],
                           'completion_gain': b['completion_gain_over_fixed_xy'],
                           'ten_percent_cost_saving': b['ten_percent_episode_cost_saving']}
                          for r in usable for b in r['fixed_xy_comparisons']
                          if b['completion_gain_over_fixed_xy'] or b['ten_percent_episode_cost_saving']]
    training_ready = bool(audit['complete_valid'] and audit['paired_dataset_valid'] and len(usable) == len(output))
    # Labels are development evidence, not a learned method. Admission requires
    # joint-program validation and independent synthesis/transfer beyond this file.
    return seal({'schema': 'single-binding-learning-headroom-v1', 'implementation_sha256': sha(__file__),
        'primary_audit': proof.relative_to(ROOT).as_posix(), 'primary_audit_sha256': sha(proof),
        'manifest_sha256': m['sha256'], 'source_case_denominator': audit['source_case_denominator'],
        'eligible_source_cases': audit['eligible_cases'], 'binding_allocations': len(output),
        'usable_allocations': len(usable), 'groups': output,
        'headroom': {'completion_opportunities_over_xy_proxy': gains,
                     'remaining_step_saving_opportunities_over_xy_proxy': savings,
                     'opportunities_over_complete_fixed_xy_controller': full_opportunities,
                     'potential_signal_for_further_synthesis': training_ready and bool(full_opportunities)},
        'training_ready': training_ready, 'canonical_training_examples': training if training_ready else [],
        'new_native_attempts': 0, 'new_model_calls': 0, 'learned_method_admitted': False,
        'scope': 'Oracle action headroom at selected development bindings. The xy proxy updates only the selected binding; complete-controller gains are checked separately against the actual fixed-xy episode. Repeated allocations from one scene are not independent task trials. Marginal effects cannot be added to predict joint policies. Even oracle headroom is not an achieved learned-policy improvement.'})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True); p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True); args = p.parse_args()
    result = analyze(args.root.resolve(), args.audit.resolve()); write_new(args.out, result)
    print(json.dumps({k: result[k] for k in ('training_ready', 'binding_allocations', 'usable_allocations', 'headroom')}), flush=True)


if __name__ == '__main__': main()
