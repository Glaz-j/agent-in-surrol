"""Eight-arm native skill comparison with transfer and actual body coverage."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, verify_seal
from repro.adaptive_monitor.scenarios import ECM
from scripts.run_skill_group_factorial_v5 import ARMS
from scripts.analyze_adaptive_monitor_factorial import summary
from scripts.analyze_skill_group_continual import paired, costs, success
from scripts.run_monitor_factorial import pair_check
from scripts.report_monitor_factorial import need


def transfer_group(task, trained):
    return 'camera_original_fallback' if task in ECM else 'trained_task_new_source' if task in trained else 'learner_new_manipulation_task'


def coverage(rows):
    rows = list(rows)
    known = [r for r in rows if r['body_attempts'] is not None]
    return {'episodes': len(rows), 'episodes_with_body_attempt': sum(r['body_attempts'] > 0 for r in known),
        'body_attempts': sum(r['body_attempts'] for r in known),
        'body_returns': sum(r['body_returns'] or 0 for r in rows),
        'group_entries': sum(r['group_entries'] or 0 for r in rows),
        'unknown_body_coverage_episodes': len(rows)-len(known)}


def analyze(out, audit_path):
    audit = read(audit_path); m = verify_seal(read(out/'manifest.json'))
    need(audit['audit_valid'] and audit['factorial_complete'], 'complete skill factorial audit required')
    need(audit['manifest_sha256'] == m['sha256'] and audit['results_sha256'] == sha(out/'results.json'), 'audited result drift')
    need(m['schema'] in ('skill-group-factorial-v5',), 'unsupported factorial schema')
    version = m['schema'].rsplit('-', 1)[1]
    need(audit['auditor_sha256'] == sha(ROOT/f'scripts/report_skill_group_factorial_{version}.py'), 'learning auditor drift')
    need(audit['execution_auditor_sha256'] == sha(ROOT/f'scripts/audit_skill_group_{version}_snapshot.py'), 'execution auditor drift')
    if version == 'v5':
        need(audit['acquisition_auditor_sha256'] == sha(ROOT/'scripts/audit_skill_group_reachable_learning.py'), 'acquisition auditor drift')
    for path, expected in audit['matrix_sha256'].items(): need(sha(out/path) == expected, 'audited matrix drift')
    for path, expected in m['inputs'].items(): need(sha(out/path) == expected, 'frozen parent/input drift')
    cases = {c['id']: c for c in m['cases'] if c['split'] == 'evaluation'}
    need(len(cases) == 220 and m['arms'] == list(ARMS), 'eight-arm full-task evaluation required')
    parents = {i: read(out/'parents'/f'{i}.json') for i in {c['program'] for c in m['cases']}}
    trained = {parents[c['program']]['task'] for c in m['cases'] if c['split'] == 'development'}
    matrices = {arm: read(out/'matrices/evaluation'/(arm+'.json')) for arm in ARMS}
    execution = audit['execution']; arms = {}; task_rows = []
    for arm, matrix in matrices.items():
        need(set(matrix) == set(cases), 'evaluation case coverage differs')
        by_transfer, by_task = defaultdict(list), defaultdict(list)
        for cid, row in matrix.items():
            task = parents[cases[cid]['program']]['task']
            by_transfer[transfer_group(task, trained)].append(row)
            by_task[(task, cases[cid]['condition_group'])].append(row)
        arms[arm] = {**summary(matrix.values()),
            'conditions': {condition: summary(matrix[cid] for cid, case in cases.items() if case['condition_group'] == condition)
                           for condition in ('clean', 'strong', 'novel')},
            'transfer_groups': {group: summary(rows) for group, rows in by_transfer.items()},
            'actual_body_coverage': coverage(r for r in execution['episode_rows'] if r['path'].startswith('evaluation/'+arm+'/'))}
        task_rows.extend({'arm': arm, 'task': task, 'condition': condition, **summary(rows)}
                         for (task, condition), rows in sorted(by_task.items()))
    comparisons = [('original', arm) for arm in ARMS if arm != 'original']
    comparisons += [(arm, 'joint') for arm in ('A', 'B', 'stack', 'atomic', 'fixed')]
    paired_rows = []
    for left, right in comparisons:
        identical, changed = 0, []
        for cid in cases:
            a, b = matrices[left][cid], matrices[right][cid]
            if a['valid'] and b['valid']:
                pair_check(a['result'], b['result'])
                hashes_a, hashes_b = a['result']['evidence_sha256'], b['result']['evidence_sha256']
                identical += all(hashes_a.get(name) is not None and hashes_a[name] == hashes_b.get(name)
                                 for name in ('actions.json', 'final_state.json'))
            if success(a) != success(b):
                changed.append({'case': cid, 'task': parents[cases[cid]['program']]['task'],
                                'condition': cases[cid]['condition_group'], 'reference_success': success(a), 'candidate_success': success(b)})
        paired_rows.append({'reference': left, 'candidate': right, **paired(matrices[left], matrices[right], cases),
            'identical_actions_and_final_state': identical, 'changed_cases': changed,
            'by_transfer_group': {group: paired(matrices[left], matrices[right], [cid for cid, case in cases.items()
                if transfer_group(parents[case['program']]['task'], trained) == group]) for group in arms[left]['transfer_groups']}})
    report = read(out/'results.json')
    need(report['evaluation_plan_sha256'] == sha(out/'evaluation-plan.json'), 'sealed deployment plan drift')
    plans = verify_seal(read(out/'evaluation-plan.json'))['plans']
    deployment = {arm: {'candidate_id': plan['candidate']['id'] if plan['candidate'] else None,
        'structure': plan['candidate']['structure'] if plan['candidate'] else None,
        'version_ids': [v['id'] for v in plan['candidate']['versions']] if plan['candidate'] else [],
        'policy_kind': plan['policy']['kind'] if plan['policy'] else 'original',
        'source_ref': plan['ref']} for arm, plan in plans.items()}
    model_groups = defaultdict(lambda: {'attempts': 0, 'known_tokens': 0, 'unknown_tokens': 0})
    for r in execution['model_results']:
        group = '/'.join(r['path'].split('/')[:2]); model_groups[group]['attempts'] += 1
        model_groups[group]['known_tokens'] += r['tokens']['total_tokens'] if r['tokens'] else 0
        model_groups[group]['unknown_tokens'] += int(r['tokens'] is None)
    return {'schema': 'skill-group-factorial-analysis-v1', 'audit_sha256': sha(audit_path), 'analysis_sha256': sha(__file__),
        'arms': arms, 'paired_comparisons': paired_rows, 'per_task_condition': task_rows,
        'sealed_deployment_structures': deployment,
        'campaign_costs': costs(report['budget']['attempts']), 'new_model_cost_groups': dict(model_groups),
        'historical_rejected_initialization': m['historical_rejected_attempts'],
        'historical_acquisition_diagnostic': m.get('historical_acquisition_diagnostic'),
        'physical_attempts': execution['physical_attempts_verified'], 'invalid_executions': execution['invalid_executions'],
        'notes': ['Each arm evaluates 100 clean, 60 strong and 60 novel-disturbance scenes. Training families use new source programs; learner-new manipulation families are separated from camera fallback.',
                  'A optimizes structure and bodies with a fixed version; B learns routing for the shared seed; stack fits routing after A selection; joint uses routing evidence during search. Atomic and fixed boundaries receive their own searches.',
                  ('V3 retains its original cap-one temporal sampler; the later acquisition diagnostic does not rewrite its outcomes.' if version == 'v3' else 'V5 uses the audited reachability compiler, consistent fixed-structure request contracts and up to two guard-feasible probes per scene/version. All eight arms receive this acquisition rule where needed. The initialization and method-development diagnostic are historical exposed-development evidence; no old learned model or held-out outcome trains these branches.'),
                  'Report actual body execution separately from completion. Unused or unmatched versions and original fallbacks cannot establish successful skill transfer.',
                  'Failures and rejected calls retain all recorded costs. Shared seed/atomic data, calibration and evaluation are included once in campaign totals; no invented equal per-arm allocation of shared history.',
                  'Durations are summed resource time, not elapsed campaign duration. Repeated paired scenes across arms are correlated. Sequential task orders and negative transfer require the separate continual study.']}


def markdown(result):
    lines = ['# Native skill structure and conditional version factorial', '',
             '| Arm | Clean | Strong | Novel | Total | Evaluation episodes with skill-body execution | Queries |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for arm, r in result['arms'].items():
        values = [f"{r['conditions'][c]['successes']}/{r['conditions'][c]['episodes']}" for c in ('clean', 'strong', 'novel')]
        lines.append(f"| {arm} | {' | '.join(values)} | {r['successes']}/{r['episodes']} | {r['actual_body_coverage']['episodes_with_body_attempt']} | {r['known_queries']} |")
    lines += ['', '| Reference → joint | Repairs | Regressions | Identical trajectories |', '|---|---:|---:|---:|']
    for r in result['paired_comparisons']:
        if r['candidate'] == 'joint':
            lines.append(f"| {r['reference']} → joint | {r['repairs']} | {r['regressions']} | {r['identical_actions_and_final_state']}/{r['episodes']} |")
    lines += ['', *['- '+note for note in result['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path); parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); result = analyze(args.root.resolve(), args.audit.resolve())
    write_new(args.out, result)
    with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as handle: handle.write(markdown(result))
    print(json.dumps({'physical_attempts': result['physical_attempts'], 'invalid_executions': result['invalid_executions']}))


if __name__ == '__main__': main()
