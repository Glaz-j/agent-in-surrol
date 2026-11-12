"""Rebuild inline skill grouping and independently verify native parity evidence."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.report_skill_roles_preflight import NativeEvidence, need
from scripts.run_skill_groups_preflight import implementation, application, compare, ARMS
from repro.program_learning.artifacts import read, write_new, sha, original_program
from repro.paired.suite import TASKS


def audit(out):
    a = NativeEvidence(out, implementation())
    m = a.m
    report = read(out/'results.json')
    need(m['arms'] == list(ARMS) and m['limits'] == {'rollout': 150, 'model_call': 0}, 'parity arm/budget coverage differs')
    first = [('NeedlePick', 1), ('BiPegTransfer', 2), ('ActiveTrack', 0)]
    programs = first+[(t, s) for s in range(3) for t in TASKS if (t, s) not in first]
    expected_cases = [{'id': f'p{i}-s1340', 'program': i, 'seed': 1340, 'condition': 'clean', 'task': t, 'source': s}
                      for i, (t, s) in enumerate(programs)]
    need(m['cases'] == expected_cases, 'task/source/scene coverage differs')
    apps, expected_apps, coverage = {}, set(), {}
    for c in m['cases']:
        i = c['program']
        parent = original_program(c['source'], c['task'])
        need(read(out/'parents'/f'{i}.json') == parent, 'original source differs')
        ref = {'kind': 'inline_group_preflight', 'parent_program_sha256': parent['sha256']}
        for arm in ARMS:
            app = application(parent, arm, ref)
            path = out/'applications'/arm/(c['id']+'.json')
            need(read(path) == app, 'group compilation differs')
            expected_apps.add(path)
            apps[(c['id'], arm)] = app
            if arm in ('atomic', 'merged'):
                coverage.setdefault(str(i), {'task': c['task'], 'source': c['source']})[arm] = {k: app['graph'][k] for k in
                    ('static_groups', 'static_calls', 'unique_interfaces', 'direct_native_actions', 'unwrapped_native_actions', 'barriers')}
    need(read(out/'coverage.json') == coverage, 'static role coverage differs')
    comparisons, comparison_hashes = [], {}
    per_arm = {arm: {'episodes': 0, 'successes': 0, 'steps': 0, 'queries': 0, 'group_entries': 0,
                     'action_dispatches': 0, 'body_attempts': 0, 'body_returns': 0} for arm in ARMS}
    for batch in (m['cases'][:3], m['cases'][3:]):
        for c in batch:
            rows = {arm: a.episode(c, arm, apps[(c['id'], arm)]['program']) for arm in ARMS}
            for arm, row in rows.items():
                if row['valid']:
                    dest = (out/row['result_path']).parent
                    assistants = [v for v in read(dest/'native_runtime/messages.json') if v.get('role') == 'assistant']
                    need(assistants == apps[(c['id'], arm)]['program']['responses'], 'native dispatched source differs')
            parity = compare(out, rows)
            path = out/'comparisons'/(c['id']+'.json')
            need(read(path) == {'case': c, 'rows': rows, 'parity': parity}, 'native parity record differs')
            comparison_hashes[c['id']] = sha(path)
            comparisons.append({'case': c, 'parity': parity})
            for arm, row in rows.items():
                totals = per_arm[arm]
                totals['episodes'] += 1
                totals['successes'] += int(bool(row['valid'] and row['result']['success']))
                totals['steps'] += (row['result'] or {}).get('env_steps', 0) or 0
                totals['queries'] += (row['result'] or {}).get('public_state_queries', 0) or 0
                if arm != 'original' and 'checks' in parity:
                    for key in ('group_entries', 'action_dispatches', 'body_attempts', 'body_returns'): totals[key] += parity['checks'][arm][key]
        if not all(r['parity']['valid'] for r in comparisons): break
    complete = len(comparisons) == 30 and all(r['parity']['valid'] for r in comparisons)
    expected_report = {'schema': 'inline-skill-groups-preflight-results-v1', 'status': 'finished' if complete else 'parity_failure',
        'manifest_sha256': m['sha256'], 'completed_programs': len(comparisons), 'valid_programs': sum(r['parity']['valid'] for r in comparisons),
        'comparison_sha256': comparison_hashes, 'budget': a.budget}
    need(report == expected_report, 'terminal counts/provenance differ')
    need(set((out/'applications').rglob('*.json')) == expected_apps, 'unexpected applications')
    need(set((out/'comparisons').glob('*.json')) == {out/'comparisons'/(c['case']['id']+'.json') for c in comparisons}, 'unexpected comparisons')
    return {'schema': 'inline-skill-groups-preflight-audit-v1', 'audit_valid': True, 'complete_parity': complete,
        'manifest_sha256': m['sha256'], 'results_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'native_auditor_sha256': sha(ROOT/'scripts/report_diagnosis_operator_factorial.py'),
        'evidence_auditor_sha256': sha(ROOT/'scripts/report_skill_roles_preflight.py'),
        **a.finish_native(report), 'comparisons': comparisons, 'per_arm': per_arm, 'episode_rows': a.episodes, 'coverage': coverage,
        'scope': 'native group/compiler/memory callback parity only; no learned structure, competence, transfer or continual-learning benefit claim'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    try: result = audit(args.root.resolve())
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('episode_rows', 'comparisons', 'coverage')}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__': raise SystemExit(main())
