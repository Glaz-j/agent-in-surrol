"""Verify complete fixed-winner ablations and report paired mechanism evidence."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha
from repro.program_learning.budget import BudgetLedger
from repro.adaptive_monitor.engine import application
from repro.adaptive_monitor.evidence import alarms
from repro.adaptive_monitor.scenarios import ECM, specification
from repro.recovery_discovery.ablation import variants, ARMS
from repro.recovery_discovery.execution_audit import audit as execution_audit
from scripts.run_recovery_ablation import verify_inputs, cases_for, PRIOR
from scripts.report_monitor_factorial import need, pair_check


def paired(left, right):
    need(set(left) == set(right), 'paired case coverage differs')
    gains = losses = both = neither = invalid = 0
    for cid, a in left.items():
        b = right[cid]
        if not (a['valid'] and b['valid']):
            invalid += 1
            continue
        pair_check(a['result'], b['result'])
        x, y = bool(a['result']['success']), bool(b['result']['success'])
        gains += not x and y
        losses += x and not y
        both += x and y
        neither += not x and not y
    return {'cases': len(left), 'valid_pairs': len(left)-invalid, 'invalid_pairs': invalid,
            'gains': gains, 'regressions': losses, 'both_succeed': both, 'both_fail': neither,
            'net_success_difference': gains-losses}


def verify_row(out, arm, case, row, program, policy, episode):
    path = f'evaluation/{arm}/{case["id"]}'
    dest = out/path
    need(row['result_path'] == path+'/result.json', 'matrix episode path differs')
    job = read(dest.parent/(dest.name+'-job.json'))
    spec = specification(case['parameters'], program['task'], program['max_episode_steps'])
    need(job['case'] == {'id': path, 'seed': case['seed'], 'condition': spec['condition']},
         'case differs from frozen scene')
    need(job['scenario_parameters'] == case['parameters'], 'physical condition differs')
    need(job['program'] == program and job['policy'] == policy, 'executed variant differs')
    result = read(dest/'result.json') if (dest/'result.json').exists() else None
    need(row['result'] == result and row['receipt'] == read(dest/'receipt.json'), 'matrix evidence differs')
    need(row['valid'] == episode['valid'], 'matrix validity differs')
    need(row['model_wall_s'] == (0 if result and result['model_calls'] == 0 else None),
         'unaccounted model cost')
    if result:
        need(result['model_calls'] == result['model_tokens'] == 0, 'unexpected model execution')


def summarize(out, rows):
    total = {'cases': len(rows), 'valid': 0, 'successes': 0, 'physical_steps': 0,
             'state_queries': 0, 'unknown_cost_episodes': 0, 'repair_calls': 0,
             'positive_step_repairs': 0, 'zero_step_repairs': 0, 'repair_steps': 0,
             'unknown_monitor_results': 0, 'invalid_monitor_evidence': 0}
    for row in rows.values():
        total['valid'] += row['valid']
        total['successes'] += bool(row['valid'] and row['result']['success'])
        result = row['result']
        for key, field in [('physical_steps', 'env_steps'), ('state_queries', 'public_state_queries')]:
            total[key] += (result.get(field) or 0) if result else 0
        total['unknown_cost_episodes'] += not result or any(result.get(k) is None for k in ('env_steps', 'public_state_queries'))
        dest = (out/row['result_path']).parent
        if (dest/'allocation-summary.json').exists():
            try:
                evidence = alarms(dest)
            except (ValueError, KeyError, TypeError):
                total['invalid_monitor_evidence'] += 1
                continue
            repairs = [e for e in evidence['events'] if e.get('repair_invoked')]
            total['repair_calls'] += len(repairs)
            total['positive_step_repairs'] += sum(e['steps'] > 0 for e in repairs)
            total['zero_step_repairs'] += sum(e['steps'] == 0 for e in repairs)
            total['repair_steps'] += sum(e['steps'] for e in repairs)
            total['unknown_monitor_results'] += evidence['unknown_monitor_results']
    return total


def audit(out):
    m = verify_inputs(out)
    need(m['schema'] == 'recovery-winner-ablation-v1' and m['arms'] == list(ARMS), 'ablation protocol differs')
    prior = ROOT/PRIOR
    need(m['cases'] == cases_for(m['cohort'], read(prior/'manifest.json')), 'cohort construction differs')
    need(len({c['id'] for c in m['cases']}) == len(m['cases']), 'duplicate case id')
    winner = read(prior/'evaluation-plan.json')['random_search']['candidate']
    need(read(out/'winner.json') == winner, 'not the historical winning candidate')
    plans = variants(winner)
    need(read(out/'plans.json') == plans, 'variant construction differs')
    expected_attempts = len(m['cases'])*len(ARMS)
    need(m['limits'] == {'rollout': expected_attempts, 'model_call': 0}, 'fixed experiment budget differs')
    execution = execution_audit(out)
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget['unsettled'] == 0 and budget['consumed'] == m['limits'], 'incomplete or extra attempts')
    terminal = read(out/'results.json')
    need(terminal['status'] == 'finished' and terminal['manifest_sha256'] == m['sha256'], 'terminal state differs')
    need(terminal['budget'] == budget, 'terminal costs differ')
    need(set(terminal['matrix_sha256']) == set(ARMS), 'terminal arm coverage differs')
    episodes = {e['path']: e for e in execution['episode_rows']}
    need(len(episodes) == expected_attempts == execution['physical_attempts_verified'], 'execution coverage differs')
    need(len(list(out.rglob('*-job.json'))) == expected_attempts, 'extra or missing physical job')
    expected_paths = {f'evaluation/{arm}/{c["id"]}' for arm in ARMS for c in m['cases']}
    need(set(episodes) == expected_paths, 'unexpected or missing episode')
    matrices, layouts = {}, {}
    for arm in ARMS:
        mp = out/'matrices/evaluation'/f'{arm}.json'
        need(sha(mp) == terminal['matrix_sha256'][arm], 'terminal matrix binding differs')
        rows = matrices[arm] = read(mp)
        need(set(rows) == {c['id'] for c in m['cases']}, 'matrix case coverage differs')
        programs, layouts[arm] = {}, {}
        for pid in sorted({c['program'] for c in m['cases']}):
            app = application(read(out/'parents'/f'{pid}.json'), plans[arm]['candidate'], m['candidate_ref'])
            need(app == read(out/'prepared-applications'/arm/f'{pid}.json')
                 == read(out/'applications/evaluation'/arm/f'{pid}.json'), 'compiled variant differs')
            programs[pid] = app['program']
            layout = app.get('layout')
            layouts[arm][str(pid)] = {'task': app['program']['task'],
                'extra_cuts': len(layout['selected']) if layout else 0,
                'original_cells': layout['original_cells'] if layout else None,
                'compiled_cells': layout['compiled_cells'] if layout else None,
                'fallback': app.get('kind') == 'ecm_original_fallback'}
        for c in m['cases']:
            program = programs[c['program']]
            policy = None if plans[arm]['candidate'] is None or program['task'] in ECM else plans[arm]['policy']
            verify_row(out, arm, c, rows[c['id']], program, policy, episodes[f'evaluation/{arm}/{c["id"]}'])
    summaries = {arm: summarize(out, rows) for arm, rows in matrices.items()}
    comparisons = {f'original -> {arm}': paired(matrices['original'], matrices[arm]) for arm in ARMS[1:]}
    for a, b in [('instrumented_original', 'actions_only'), ('actions_only', 'full'), ('recovery_only', 'full'), ('simple', 'recovery_only'),
                 ('actions_simple', 'full'), ('full_simple_body', 'full'),
                 ('full_original_layout', 'full'), ('full_uniform_layout', 'full')]:
        comparisons[f'{a} -> {b}'] = paired(matrices[a], matrices[b])
    groups = {}
    for field in ('condition_group', 'program'):
        groups[field] = {str(value): {arm: summarize(out, {c['id']: matrices[arm][c['id']]
            for c in m['cases'] if c[field] == value}) for arm in ARMS}
            for value in sorted({c[field] for c in m['cases']})}
    historical = {}
    instrumentation_differences = []
    for cid, row in matrices['instrumented_original'].items():
        before = matrices['original'][cid]
        if not (row['valid'] and before['valid']):
            instrumentation_differences.append({'case': cid, 'reason': 'invalid_execution'})
            continue
        changed = [k for k in ('success', 'env_steps') if row['result'][k] != before['result'][k]]
        for name in ('actions.json', 'final_state.json'):
            if sha((out/row['result_path']).parent/name) != sha((out/before['result_path']).parent/name):
                changed.append(name)
        if changed: instrumentation_differences.append({'case': cid, 'fields': changed})
    if m['cohort'] == 'historical':
        for arm, previous in [('original', 'original'), ('full', 'random_search')]:
            old = read(prior/'matrices/evaluation'/f'{previous}.json')
            need(set(old) == set(matrices[arm]), 'historical case coverage differs')
            differences = []
            for cid, row in matrices[arm].items():
                before = old[cid]
                if not (row['valid'] and before['valid']):
                    differences.append({'case': cid, 'reason': 'invalid_execution'})
                    continue
                pair_check(row['result'], before['result'])
                changed = [k for k in ('success', 'env_steps', 'public_state_queries')
                           if row['result'][k] != before['result'][k]]
                for name in ('actions.json', 'final_state.json'):
                    if sha((out/row['result_path']).parent/name) != sha((prior/before['result_path']).parent/name):
                        changed.append(name)
                if changed: differences.append({'case': cid, 'fields': changed})
            historical[arm] = {'exact_physical_parity': not differences, 'differences': differences}
    return {'schema': 'recovery-winner-ablation-audit-v1', 'audit_valid': True,
        'complete_valid': execution['invalid_executions'] == 0,
        'cohort': m['cohort'], 'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
        'terminal_sha256': sha(out/'results.json'), 'physical_attempts': expected_attempts,
        'model_attempts': 0, 'summaries': summaries, 'paired_comparisons': comparisons,
        'groups': groups, 'layouts': layouts, 'historical_reproduction': historical,
        'instrumentation_physical_parity': not instrumentation_differences,
        'instrumentation_differences': instrumentation_differences,
        'execution_audit': {k: v for k, v in execution.items() if k not in ('episode_rows', 'model_results')},
        'scope': m['scope'], 'interpretation': 'Episode-level paired effects; no event-level causal attribution. '
        'Zero-step calls are not automatically failures. Exposed historical cases are not fresh confirmation.'}


def markdown(report):
    lines = ['# Fixed-winner recovery ablation', '', f"Cohort: {report['cohort']}. "
             f"Paid native attempts: {report['physical_attempts']}; model calls: 0.", '',
             '| Arm | Success / cases | Valid | Steps | Queries | Repair calls | Positive-step repairs |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for arm, s in report['summaries'].items():
        lines.append(f"| {arm} | {s['successes']}/{s['cases']} | {s['valid']} | {s['physical_steps']} | "
                     f"{s['state_queries']} | {s['repair_calls']} | {s['positive_step_repairs']} |")
    lines += ['', '| Paired comparison | Gains | Regressions | Invalid pairs |', '|---|---:|---:|---:|']
    for name, p in report['paired_comparisons'].items():
        lines.append(f"| {name} | {p['gains']} | {p['regressions']} | {p['invalid_pairs']} |")
    lines += ['', report['scope'], '', report['interpretation'], '',
              'Historical winner construction costs are shared, previously recorded costs; these 0-model ablations do not imply free discovery.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = audit(args.root.resolve())
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    if result['audit_valid']:
        with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as f:
            f.write(markdown(result))
    print(json.dumps({k: result[k] for k in ('audit_valid', 'complete_valid', 'cohort', 'physical_attempts', 'message') if k in result}))
    return 0 if result.get('complete_valid') else 2


if __name__ == '__main__': raise SystemExit(main())
