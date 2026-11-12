"""Failure-inclusive final monitor and frozen whole-program-control comparison."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, verify_seal
from repro.adaptive_monitor.scenarios import ECM
from scripts.run_monitor_factorial import pair_check
from scripts.report_monitor_factorial import need

MONITOR_ARMS = ('original', 'seed_fixed', 'A', 'random_search', 'B', 'stack', 'joint', 'threshold', 'periodic', 'direct_replan')


def summary(rows):
    rows = list(rows)
    r = {'episodes': len(rows), 'valid': sum(bool(x['valid']) for x in rows),
         'successes': sum(bool(x['valid'] and x['result'] and x['result']['success']) for x in rows)}
    for field, name in (('env_steps', 'steps'), ('public_state_queries', 'queries'), ('model_calls', 'model_calls'), ('model_tokens', 'model_tokens')):
        values = [(x['result'] or {}).get(field) for x in rows]
        r['known_'+name] = sum(v for v in values if v is not None)
        r['unknown_'+name+'_episodes'] = sum(v is None for v in values)
    r['unknown_model_cost_episodes'] = sum(bool((x['result'] or {}).get('unknown_model_costs')) for x in rows)
    return r


def checked_audit(root, path, auditor):
    a = read(path)
    need(a.get('audit_valid') and a.get('complete_valid'), 'complete final audit required')
    need(a['results_sha256'] == sha(root/'results.json') and a['manifest_sha256'] == verify_seal(read(root/'manifest.json'))['sha256'], 'audit provenance differs')
    need(a['auditor_sha256'] == sha(ROOT/'scripts'/auditor), 'auditor implementation differs')
    for rel, value in a['matrix_sha256'].items(): need(sha(root/rel) == value, 'audited matrix changed')
    return a


def group_costs(audit):
    """Disjoint accounting, without inventing equal per-arm training charges."""
    costs = defaultdict(lambda: {'physical_attempts': 0, 'invalid': 0, 'known_steps': 0, 'unknown_steps': 0,
        'known_queries': 0, 'unknown_queries': 0, 'model_attempts': 0, 'known_tokens': 0, 'unknown_token_attempts': 0,
        'model_request_seconds': 0.})
    for e in audit['episode_rows']:
        key = '/'.join(e['path'].split('/')[:2])
        c = costs[key]
        c['physical_attempts'] += 1
        c['invalid'] += int(not e['valid'])
        for field in ('steps', 'queries'):
            c['known_'+field] += e[field] or 0
            c['unknown_'+field] += int(e[field] is None)
    for e in audit.get('model_results', []):
        key = '/'.join(e['path'].split('/')[:2])
        c = costs[key]
        c['model_attempts'] += 1
        c['known_tokens'] += e['tokens']['total_tokens'] if e['tokens'] else 0
        c['unknown_token_attempts'] += int(e['tokens'] is None)
        c['model_request_seconds'] += e['wall_s']
    for field, audited in (('physical_attempts', 'physical_attempts'), ('model_attempts', 'model_attempts'),
                           ('known_tokens', 'known_tokens'), ('unknown_token_attempts', 'unknown_token_attempts')):
        need(sum(c[field] for c in costs.values()) == audit[audited], 'resource attribution differs: '+field)
    return dict(costs)


def analyze(root, audit_path, controls, control_audit_path):
    a = checked_audit(root, audit_path, 'report_adaptive_monitor_factorial.py')
    ca = checked_audit(controls, control_audit_path, 'report_adaptive_monitor_controls.py')
    m, cm = read(root/'manifest.json'), read(controls/'manifest.json')
    cases = {c['id']: c for c in m['cases'] if c['split'] == 'evaluation'}
    need(list(cases.values()) == cm['cases'] and len(cases) == 220, 'comparison scene bank differs')
    need(cm['monitor_study'] == root.relative_to(ROOT).as_posix() and cm['monitor_manifest_sha256'] == m['sha256'], 'control comparison lineage differs')
    tasks = {}
    for i in sorted({c['program'] for c in cases.values()}):
        p = read(root/'parents'/f'{i}.json')
        need(p == read(controls/'parents'/f'{i}.json'), 'comparison source program differs')
        tasks[i] = p['task']
    training = {read(root/'parents'/f'{i}.json')['task'] for i in range(3)}
    matrices = {arm: read(root/'matrices/evaluation'/(arm+'.json')) for arm in MONITOR_ARMS}
    locations = {arm: root for arm in matrices}
    for arm in cm['arms']:
        name = 'whole_program/'+arm
        matrices[name] = read(controls/'matrices/evaluation'/(arm+'.json'))
        locations[name] = controls
    arms, strata, signatures = {}, [], {}
    for arm, matrix in matrices.items():
        need(set(matrix) == set(cases), 'arm has missing or additional cases')
        arm_summary = summary(matrix.values())
        arm_summary['conditions'] = {g: summary(matrix[cid] for cid, c in cases.items() if c['condition_group'] == g)
                                     for g in ('clean', 'strong', 'novel')}
        groups = defaultdict(list)
        per_task = defaultdict(list)
        sigs = {}
        for cid, row in matrix.items():
            c = cases[cid]
            task = tasks[c['program']]
            group = 'ecm' if task in ECM else 'training_task_new_source' if task in training else 'learner_new_psm_task'
            groups[group].append(row)
            per_task[(task, c['condition_group'])].append(row)
            dest = (locations[arm]/row['result_path']).parent if row.get('result_path') else None
            sigs[cid] = (sha(dest/'actions.json'), sha(dest/'final_state.json')) if row['valid'] else None
        arm_summary['transfer_groups'] = {g: summary(rows) for g, rows in groups.items()}
        arm_summary['monitor_risk'] = a['risks'][arm] if arm in MONITOR_ARMS else None
        arm_summary['ecm_handling'] = 'original fallback' if arm in MONITOR_ARMS else 'historical full generated program or declared rejection fallback'
        arms[arm] = arm_summary
        strata.extend({'arm': arm, 'task': task, 'condition': condition, **summary(rows)} for (task, condition), rows in sorted(per_task.items()))
        signatures[arm] = sigs
    comparisons = [('original', n) for n in matrices if n != 'original']
    comparisons += [(n, 'joint') for n in ('A', 'B', 'stack', 'random_search', 'threshold', 'periodic', 'direct_replan')]
    comparisons += [('whole_program/'+n, 'joint') for n in cm['arms']]
    paired = []
    for left, right in comparisons:
        changed, identical = [], 0
        for cid, c in cases.items():
            x, y = matrices[left][cid], matrices[right][cid]
            sx, sy = bool(x['valid'] and x['result']['success']), bool(y['valid'] and y['result']['success'])
            if x['valid'] and y['valid']: pair_check(x['result'], y['result'])
            if sx != sy:
                changed.append({'case': cid, 'task': tasks[c['program']], 'condition': c['condition_group'],
                                'reference_success': sx, 'candidate_success': sy})
            identical += int(signatures[left][cid] is not None and signatures[left][cid] == signatures[right][cid])
        paired.append({'reference': left, 'candidate': right, 'episodes': len(cases),
            'repairs': sum(c['candidate_success'] for c in changed), 'regressions': sum(c['reference_success'] for c in changed),
            'identical_actions_and_final_state': identical, 'changed_cases': changed,
            'known_all_episode_step_difference': arms[right]['known_steps']-arms[left]['known_steps'],
            'known_all_episode_query_difference': arms[right]['known_queries']-arms[left]['known_queries']})
    return {'schema': 'adaptive-monitor-final-comparison-v1', 'analysis_sha256': sha(__file__),
        'audit_sha256': sha(audit_path), 'control_audit_sha256': sha(control_audit_path),
        'arms': arms, 'paired_comparisons': paired, 'per_task_condition': strata,
        'monitor_cost_groups': group_costs(a), 'control_cost_groups': group_costs(ca),
        'historical_control_generation_costs': ca['historical_generation_costs'],
        'monitor_historical_candidate_ref': m['prior_ref'], 'selections': a['selections'],
        'notes': [
            'Every arm has 220 attempts: 100 clean, 60 strong, 60 novel attenuation. The latter two are six manipulation tasks, not all ten tasks.',
            'Scene seeds are paired across arms; perturbation variants and methods sharing a scene are not independent statistical samples. Results are descriptive, without a significance claim.',
            'All failures and invalid runs remain in episode denominators and costs. Missing cost fields and unknown provider usage are explicitly retained.',
            'Success and exact physical trajectory changes are reported separately; an altered trajectory alone does not establish useful transfer.',
            'Three learner-new PSM tasks are separate from the four ECM tasks. Monitor arms use original-code ECM fallback; whole-program controls may change ECM code.',
            'Monitor silent failure is an episode-level observation metric. No comparable monitor-risk estimate is assigned to whole-program controls.',
            'Resource groups are disjoint spending records, not equalized per-arm training costs. Shared seed, A-to-stack reuse, prior memory and historical source generation remain disclosed.',
            'The new control extension has zero new model calls, but its historical program generation was paid and is reported separately.',
            'Historical monitor candidate cost is outside the new ledger. Equal runtime budgets do not establish equal end-to-end learning cost.',
            'Concurrent-run wall-clock durations include contention; action, query and token measurements are the primary cost comparisons.',
            'This analysis does not establish portability beyond SurRoL or completion of the separate continual-skill study.']}


def markdown(r):
    lines = ['# Adaptive program/monitor learning and whole-program controls', '',
             '| Arm | Clean | Strong | Novel | Total | Steps | Queries | Runtime tokens |',
             '|---|---:|---:|---:|---:|---:|---:|---:|']
    for arm, s in r['arms'].items():
        counts = [f"{s['conditions'][g]['successes']}/{s['conditions'][g]['episodes']}" for g in ('clean', 'strong', 'novel')]
        lines.append(f"| {arm} | {' | '.join(counts)} | {s['successes']}/{s['episodes']} | {s['known_steps']} | {s['known_queries']} | {s['known_model_tokens']} |")
    lines += ['', 'Costs above cover evaluation only; disjoint development, calibration and historical costs are in the accompanying JSON.', '',
              '| Reference | Candidate | Repairs | Regressions | Identical physical trajectories |', '|---|---|---:|---:|---:|']
    for p in r['paired_comparisons']:
        lines.append(f"| {p['reference']} | {p['candidate']} | {p['repairs']} | {p['regressions']} | {p['identical_actions_and_final_state']} |")
    lines += ['', *['- '+n for n in r['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--controls', type=Path, required=True)
    p.add_argument('--control-audit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = analyze(args.root.resolve(), args.audit.resolve(), args.controls.resolve(), args.control_audit.resolve())
    write_new(args.out, result)
    with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as f: f.write(markdown(result))
    print({'arms': len(result['arms']), 'comparisons': len(result['paired_comparisons'])})


if __name__ == '__main__': main()
