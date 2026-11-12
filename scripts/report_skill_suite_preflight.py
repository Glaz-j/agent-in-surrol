"""Reconstruct suite-preserving compilation and every paid native comparison."""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.report_skill_roles_preflight import NativeEvidence, need
from scripts.run_skill_suite_preflight import implementation, application, compare, cases, ARMS, frozen_prelude
from repro.program_learning.artifacts import read, write_new, sha, original_program


def audit(out):
    a = NativeEvidence(out, implementation()); m = a.m; report = read(out/'results.json')
    need(m['arms'] == list(ARMS) and m['cases'] == cases(), 'task/source/arm coverage differs')
    need(m['limits'] == {'rollout': 90, 'model_call': 0}, 'physical/model budget differs')
    apps, expected_apps, static = {}, set(), {}
    for c in m['cases']:
        parent = original_program(c['source'], c['task'])
        need(read(out/'parents'/f'{c["program"]}.json') == parent, 'original source differs')
        for arm in ARMS:
            app = application(parent, arm); apps[(c['id'], arm)] = app
            path = out/'applications'/arm/(c['id']+'.json'); expected_apps.add(path)
            need(read(path) == app, 'compiled application differs')
        generic = apps[(c['id'], 'generic')]
        text = frozen_prelude(generic['graph'], generic['versions'], generic['policy'], parent['max_episode_steps'])
        try:
            ast.parse(text); rejected = False
        except SyntaxError:
            rejected = True
        static[c['id']] = {'frozen_specializer_syntax_failure': rejected, 'static_calls': generic['graph']['static_calls'],
                          'unwrapped_native_actions': generic['graph']['unwrapped_native_actions']}
    need(read(out/'static.json') == static, 'compiler-defect fixture coverage differs')
    records, hashes = [], {}
    totals = {arm: {'episodes': 0, 'successes': 0, 'steps': 0, 'queries': 0, 'body_attempts': 0, 'body_returns': 0} for arm in ARMS}
    for batch in (m['cases'][:3], m['cases'][3:]):
        for c in batch:
            rows = {arm: a.episode(c, arm, apps[(c['id'], arm)]['program']) for arm in ARMS}
            parity = compare(out, rows)
            path = out/'comparisons'/(c['id']+'.json')
            need(read(path) == {'case': c, 'rows': rows, 'parity': parity}, 'comparison reconstruction differs')
            hashes[c['id']] = sha(path); records.append({'case': c, 'parity': parity})
            for arm, row in rows.items():
                t = totals[arm]; t['episodes'] += 1
                result = row['result'] or {}
                t['successes'] += int(bool(row['valid'] and result.get('success')))
                t['steps'] += result.get('env_steps') or 0; t['queries'] += result.get('public_state_queries') or 0
                if row['valid']:
                    dest = (out/row['result_path']).parent
                    messages = [v for v in read(dest/'native_runtime/messages.json') if v.get('role') == 'assistant']
                    need(messages == apps[(c['id'], arm)]['program']['responses'], 'actual dispatched native source differs')
                if arm != 'original' and 'checks' in parity:
                    for key in ('body_attempts', 'body_returns'): t[key] += parity['checks'][arm][key]
        if not all(r['parity']['valid'] for r in records): break
    complete = len(records) == len(m['cases']) and all(r['parity']['valid'] for r in records)
    need(report == {'schema': 'skill-suite-preflight-results-v1', 'status': 'finished' if complete else 'parity_failure',
        'manifest_sha256': m['sha256'], 'completed_programs': len(records), 'valid_programs': sum(r['parity']['valid'] for r in records),
        'comparison_sha256': hashes, 'budget': a.budget}, 'terminal accounting differs')
    need(set((out/'applications').rglob('*.json')) == expected_apps, 'unaccounted applications')
    need(set((out/'comparisons').glob('*.json')) == {out/'comparisons'/(r['case']['id']+'.json') for r in records}, 'unaccounted comparisons')
    return {'schema': 'skill-suite-preflight-audit-v1', 'audit_valid': True, 'complete_parity': complete,
        'manifest_sha256': m['sha256'], 'results_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'native_auditor_sha256': sha(ROOT/'scripts/report_diagnosis_operator_factorial.py'),
        'evidence_auditor_sha256': sha(ROOT/'scripts/report_skill_roles_preflight.py'),
        **a.finish_native(report), 'per_arm': totals, 'comparisons': records, 'episode_rows': a.episodes, 'static': static,
        'scope': 'Native compiler parity and fixture memory only; no learned skill or transfer benefit claim'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path); parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try: result = audit(args.root.resolve())
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('comparisons', 'episode_rows', 'static')}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__': raise SystemExit(main())
