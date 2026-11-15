"""Reconstruct policy-relative training, deployed selection and native costs."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.recovery_continuation.compiler import application as probe_application
from repro.recovery_continuation.evidence import paired_label
from repro.recovery_joint.compiler import body_digest
from repro.recovery_policy_learning import study
from repro.recovery_policy_learning.model import fit
from repro.recovery_refinement.gate import decide
from repro.recovery_search.execution_audit import audit as execution_audit
from scripts.run_monitor_factorial import FIXED, points
from scripts.report_monitor_factorial import need, pair_check
from scripts.report_recovery_joint_pilot import verify_matrix
from scripts.run_recovery_policy_learning import verify, implementation, probe_apps


def summarize(rows):
    return {'cases': len(rows), 'valid': sum(r['valid'] for r in rows.values()),
            'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values()),
            'physical_steps': sum((r['result'] or {}).get('env_steps') or 0 for r in rows.values()),
            'state_queries': sum((r['result'] or {}).get('public_state_queries') or 0 for r in rows.values())}


def contrast(left, right):
    need(set(left) == set(right), 'contrast case sets differ')
    valid = all(r['valid'] for r in [*left.values(), *right.values()])
    return {'complete_valid': valid,
            'gains': [cid for cid in left if valid and not left[cid]['result']['success'] and right[cid]['result']['success']],
            'regressions': [cid for cid in left if valid and left[cid]['result']['success'] and not right[cid]['result']['success']],
            'left': summarize(left), 'right': summarize(right)}


def audit(out):
    m, terminal = verify(out), read(out/'results.json')
    parents = {i: read(out/'parents'/f'{i}.json') for i in range(3)}
    need(m['schema'] == 'recovery-policy-learning-v1' and m['cases'] == study.cases(parents)
         and m['arms'] == list(study.ARMS) and m['body_ids'] == list(study.BODY_IDS)
         and m['modes'] == {k: list(v) for k, v in study.MODES.items()}
         and m['libraries'] == {k: list(v) for k, v in study.LIBRARIES.items()}
         and m['checkpoint_cap'] == 3 and m['limits'] == {'rollout': 684, 'model_call': 0}
         and m['fit'] == {'max_depth': 3, 'min_leaf_clusters': 2, 'margin': 0.}, 'frozen design differs')
    need(terminal['status'] == 'finished' and terminal['manifest_sha256'] == m['sha256'], 'terminal binding differs')
    objects = read(out/'objects.json')
    bodies = {b['id']: b for b in objects['bodies']}
    train, gate = ([c for c in m['cases'] if c['phase'] == phase] for phase in ('train', 'gate'))
    execution = execution_audit(out, implementation())
    episodes = {e['path']: e for e in execution['episode_rows']}
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget == terminal['budget'] and not budget['unsettled'] and budget['consumed']['model_call'] == 0, 'budget differs')
    need(len(episodes) == len(list(out.rglob('*-job.json'))) == budget['consumed']['rollout'], 'native coverage differs')
    covered, references, plans = set(), {}, {}
    for policy in ('none', 'simple'):
        apps = {pid: probe_application(parent, objects['base'], m['ref'], candidate_id='pr_reference_'+policy,
                    prefix_policy=policy, suffix_policy=policy) for pid, parent in parents.items()}
        for pid, app in apps.items():
            need(app == read(out/'prepared/references'/policy/f'{pid}.json'), 'reference compilation differs')
        references[policy] = verify_matrix(out, 'references/'+policy, train, apps, FIXED, episodes, covered)
        plans[policy] = study.point_plan(out, train, references[policy], m['checkpoint_cap'])
    plan = verify_seal(read(out/'training-plan.json'))
    need(plan['plans'] == plans and plan['reference_hashes'] == {
        policy: sha(out/'matrices/references'/f'{policy}.json') for policy in references}, 'training point selection differs')
    need(sha(out/'training-plan.json') == terminal['training_plan_sha256'], 'training plan digest differs')
    records, training, all_samples = {}, {}, {}
    for mode, (prefix, suffix) in study.MODES.items():
        expected_probes = {name: [] for name in study.BODY_IDS}
        planned = {(row['case'], p['point']['index']): p for row in plans[prefix] for p in row['selected']}
        for index, group in study.groups(train, plans[prefix]).items():
            apps = {action: probe_apps(out, objects, m['ref'], mode, index, action, group)
                    for action in ('skip', *study.BODY_IDS)}
            rows = {action: verify_matrix(out, f'train/{mode}/point-{index}/{action}', group, apps[action], FIXED, episodes, covered)
                    for action in ('skip', *study.BODY_IDS)}
            for case in group:
                cid, pid = case['id'], case['program']
                control = rows['skip'][cid]
                if control['valid']:
                    need([p for p in points(out, control) if p['index'] == index] == [planned[cid, index]['point']],
                         'paired roll-in differs from reference state')
                for name in study.BODY_IDS:
                    label, reason = paired_label(out, case, apps['skip'][pid], apps[name][pid], control, rows[name][cid])
                    label = study.training_sample(mode, label)
                    if label is not None:
                        need(label['repair_invocations_before'] == planned[cid, index]['repair_invocations_before'], 'repair budget differs')
                    expected_probes[name].append({'case': cid, 'checkpoint': index, 'control': control,
                        'probe': rows[name][cid], 'sample': label, 'excluded_reason': reason})
        records[mode], training[mode], all_samples[mode] = {}, {}, {}
        for name in study.BODY_IDS:
            directory = out/'learning'/mode/name
            probes = expected_probes[name]
            need(len(probes) == len(planned) and probes == read(directory/'probes.json'), 'training pair coverage differs')
            samples = [p['sample'] for p in probes if p['sample'] is not None]
            need(samples == read(directory/'samples.json'), 'bound policy-relative labels differ')
            complete = (all(r['valid'] for r in references[prefix].values()) and bool(samples) and len(samples) == len(probes)
                        and all(p['control']['valid'] and p['probe']['valid'] for p in probes))
            model = fit(samples, body_digest(bodies[name]['body']), **m['fit']) if complete else None
            record = study.training_record(mode, body_digest(bodies[name]['body']), plans[prefix], references[prefix], probes, samples, model)
            need(record == read(directory/'record.json'), 'fit or disposition differs')
            records[mode][name], all_samples[mode][name] = record, samples
            training[mode][name] = {k: record[k] for k in ('status', 'planned_pairs', 'retained_samples', 'excluded_samples', 'positive_samples')}
            training[mode][name]['success_gains'] = sum(not s['control_success'] and s['probe_success'] for s in samples)
            training[mode][name]['success_regressions'] = sum(s['control_success'] and not s['probe_success'] for s in samples)
    specs = study.libraries(objects, records)
    gate_plan = verify_seal(read(out/'gate-plan.json'))
    need(gate_plan['specs'] == specs and sha(out/'gate-plan.json') == terminal['gate_plan_sha256'], 'sealed deployment plan differs')
    expected_ref = {'path': (out/'training-plan.json').relative_to(ROOT).as_posix(), 'sha256': sha(out/'training-plan.json')}
    need(gate_plan['ref'] == expected_ref and gate_plan['training_records'] == {
        mode: {name: sha(out/'learning'/mode/name/'record.json') for name in study.BODY_IDS} for mode in study.MODES}, 'deployment training bindings differ')
    apps = {arm: study.gate_applications(out, gate, objects, specs[arm], expected_ref, arm) for arm in study.ARMS}
    need(gate_plan['program_sha256'] == {arm: {str(pid): app['program']['sha256'] for pid, app in group.items()}
                                       for arm, group in apps.items()}, 'deployed program hashes differ')
    need(set(terminal['gate_matrices']) == set(study.ARMS), 'gate coverage differs')
    matrices, events = {}, {}
    for arm in study.ARMS:
        need(sha(out/'matrices/gate'/f'{arm}.json') == terminal['gate_matrices'][arm], 'gate matrix digest differs')
        matrices[arm] = verify_matrix(out, 'gate/'+arm, gate, apps[arm], FIXED, episodes, covered)
        events[arm] = study.body_events(out, matrices[arm], specs[arm], objects['base'])
    need(covered == set(episodes), 'unaccounted native execution')
    expected_attempts = 2*len(train)+sum(2*sum(len(row['selected']) for row in p)*(1+len(study.BODY_IDS)) for p in plans.values())+len(gate)*len(study.ARMS)
    need(len(episodes) == expected_attempts <= m['limits']['rollout'], 'native attempt formula differs')
    for arm in study.ARMS:
        for cid, row in matrices[arm].items():
            if row['valid'] and matrices['simple'][cid]['valid']:
                pair_check(matrices['simple'][cid]['result'], row['result'])
    unknown = sum(e['steps'] is None or e['queries'] is None for e in episodes.values())
    all_valid = (not execution['invalid_executions'] and not unknown
                 and all(r['status'] == 'fitted' for group in records.values() for r in group.values())
                 and all(e['matches'] for group in events.values() for e in group))
    paired_targets = []
    for left, right in (('nn', 'ns'), ('sn', 'ss')):
        for name in study.BODY_IDS:
            a = {s['id'].split('/', 1)[1].rsplit('/', 1)[0]: s for s in all_samples[left][name]}
            b = {s['id'].split('/', 1)[1].rsplit('/', 1)[0]: s for s in all_samples[right][name]}
            if all_valid:
                need(set(a) == set(b), 'suffix-factor sample coverage differs')
            for key in sorted(set(a) & set(b)):
                need(a[key]['physical_prefix_sha256'] == b[key]['physical_prefix_sha256']
                     and a[key]['checkpoint_sha256'] == b[key]['checkpoint_sha256'], 'suffix factor changed paired state')
                paired_targets.append({'left': left, 'right': right, 'body': name, 'pair': key,
                    'left_value': a[key]['value'], 'right_value': b[key]['value'],
                    'nonpositive_to_positive': a[key]['value'] <= 0 < b[key]['value']})
    contrasts = {}
    for library in study.LIBRARIES:
        for left, right in (('nn', 'ns'), ('sn', 'ss'), ('nn', 'sn'), ('ns', 'ss')):
            contrasts[f'{left}_to_{right}/{library}'] = contrast(matrices[left+'_'+library], matrices[right+'_'+library])
    admissions = {}
    fixed_arms = ['simple', *[mode+'_fixed' for mode in study.MODES]]
    for mode in study.MODES:
        for library in ('matched', 'unfed'):
            arm = mode+'_'+library
            new_ids = study.LIBRARIES[library][2:]
            decision = decide(matrices[arm], {'simple': matrices['simple'], 'fixed_library': matrices[mode+'_fixed']},
                              events[arm], new_ids, training_valid=all_valid)
            decision['strong_reference_arms'] = fixed_arms
            decision['eligible_against_all_fixed'] = False
            if all_valid:
                success = {cid for cid, r in matrices[arm].items() if r['result']['success']}
                union = {cid for ref in fixed_arms for cid, r in matrices[ref].items() if r['result']['success']}
                used = set(decision['new_body_positive_step_cases'])
                summary = summarize(matrices[arm])
                same = all(success == {cid for cid, r in matrices[ref].items() if r['result']['success']} for ref in fixed_arms)
                cost_gain = (same and bool(used) and summary['physical_steps'] <= .9*min(summarize(matrices[ref])['physical_steps'] for ref in fixed_arms)
                             and summary['state_queries'] <= min(summarize(matrices[ref])['state_queries'] for ref in fixed_arms))
                decision.update(unique_gains_over_all_fixed=sorted(success-union), regressions_vs_all_fixed=sorted(union-success),
                                cost_gain_vs_all_fixed=bool(cost_gain),
                                eligible_against_all_fixed=bool(not (union-success) and ((success-union) & used or cost_gain)))
            admissions[arm] = decision
    allocation = {}
    for mode, (prefix, suffix) in study.MODES.items():
        count = sum(len(row['selected']) for row in plans[prefix])
        allocation[mode] = {'shared_reference_attempts': len(train), 'shared_skip_attempts': count,
            'attempts_per_body': count,
            'standalone_training_attempts_per_library': {name: len(train)+count*(1+len(ids)) for name, ids in study.LIBRARIES.items()}}
    return {'schema': 'recovery-policy-learning-audit-v1', 'audit_valid': True, 'complete_valid': all_valid,
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'training': training, 'training_allocation': allocation, 'paired_continuation_targets': paired_targets,
        'validation': {arm: summarize(rows) for arm, rows in matrices.items()}, 'factorial_contrasts': contrasts,
        'body_events': events, 'generated_body_admissions': admissions,
        'any_generated_body_admitted': any(d['eligible_against_all_fixed'] for d in admissions.values()),
        'new_native_costs': {'attempts': len(episodes), 'physical_steps': sum(e['steps'] or 0 for e in episodes.values()),
            'state_queries': sum(e['queries'] or 0 for e in episodes.values()), 'invalid_executions': execution['invalid_executions'],
            'unknown_cost_episodes': unknown, 'model_calls': 0}, 'inherited_costs': objects['inherited_costs'],
        'scope': m['scope'], 'ten_seed_extension_executed': False, 'final_screening_executed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.root.resolve())
    write_new(args.out, result)
    print(json.dumps({k: result[k] for k in ('complete_valid', 'validation', 'any_generated_body_admitted', 'new_native_costs')}))
    return 0 if result['complete_valid'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
