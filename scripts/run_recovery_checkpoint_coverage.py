"""Exhaust reachable checkpoints of the unchanged historical recovery winner."""
import argparse
import copy
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_search.engine import execute_one
from repro.recovery_search.execution_audit import audit as execution_audit
from scripts.run_monitor_factorial import points, sample, select_points
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation
from scripts.run_recovery_fixed_pool import published

PRIOR = ROOT/'runs/adaptive-monitor-factorial-v1-20261112'
PID = 'random_search/bounded_completion_release_first'
OLD_AUDIT = ROOT/'results/adaptive-monitor-factorial-v1-20261112/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-checkpoint-coverage-v1.md'


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'repro/recovery_search/engine.py',
             ROOT/'repro/recovery_search/execution_audit.py', ROOT/'scripts/run_monitor_factorial.py']
    return {'native_base': native_implementation(),
            'coverage': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def eligible_probes(checkpoints):
    """Enumerate executable point/actions without reading task outcomes."""
    indices = [p['index'] for p in checkpoints]
    if len(indices) != len(set(indices)):
        raise ValueError('duplicate checkpoint index')
    result = []
    for p in sorted(checkpoints, key=lambda p: p['index']):
        if not p['allowed'] or p['remaining'] <= 0:
            continue
        actions = ['check', 'repair']
        if p['features'][7] > .5:
            actions.append('refresh')
        result.extend({'point': copy.deepcopy(p), 'action': action} for action in actions)
    return result


def prepare(out):
    audit = read(OLD_AUDIT)
    prior_m = verify_seal(read(PRIOR/'manifest.json'))
    if (not audit['audit_valid'] or not audit['complete_valid']
            or audit['manifest_sha256'] != prior_m['sha256']
            or audit['results_sha256'] != sha(PRIOR/'results.json')):
        raise ValueError('complete matching historical audit required')
    rp = PRIOR/'learning'/PID/'record.json'
    pp = PRIOR/'learning'/PID/'warm/probe-plan.json'
    record, old_plan = read(rp), read(pp)
    external = {p.relative_to(ROOT).as_posix(): sha(p) for p in
                (OLD_AUDIT, PRIOR/'manifest.json', PRIOR/'results.json', rp, pp, PROTOCOL)}
    cases = [c for c in prior_m['cases'] if c['split'] == 'development']
    if len(cases) != 9 or set(record['none']) != {c['id'] for c in cases}:
        raise ValueError('all nine warm development cases required')
    entries, jobs = {}, []
    for c in cases:
        cid = c['id']
        control = record['none'][cid]
        path = PRIOR/control['result_path']
        if (not control['valid'] or read(path) != control['result']
                or sha(path) != control['receipt']['result_sha256']):
            raise ValueError('invalid historical control binding')
        directory = path.parent
        if read(directory/'receipt.json') != control['receipt']:
            raise ValueError('historical receipt differs')
        for p in (path, directory/'receipt.json', directory/'program.json'):
            external[p.relative_to(ROOT).as_posix()] = sha(p)
        for rel, expected in control['result']['evidence_sha256'].items():
            p = directory/rel
            if sha(p) != expected:
                raise ValueError('historical evidence drift')
            external[p.relative_to(ROOT).as_posix()] = expected
        program = verify_seal(read(directory/'program.json'))
        if program['sha256'] != control['result']['program_sha256']:
            raise ValueError('historical compiled program differs')
        checkpoints = points(PRIOR, control)
        # Decision files supply checkpoint states; explicitly bind them as well.
        for p in sorted((directory/'allocation/decisions').glob('*.json')):
            external[p.relative_to(ROOT).as_posix()] = sha(p)
        old_points = old_plan['selected'][cid]
        if old_points != select_points(checkpoints, prior_m['checkpoint_cap_per_case']):
            raise ValueError('historical selector reconstruction differs')
        old_indices = [p['index'] for p in old_points]
        entries[cid] = {'case': c, 'control': control, 'program': program,
                        'checkpoints': checkpoints, 'old_selected': old_indices}
        for probe in eligible_probes(checkpoints):
            idx, action = probe['point']['index'], probe['action']
            jobs.append({'id': f'{cid}/p{idx}/{action}', 'case_id': cid, **probe,
                         'old_selected': idx in old_indices,
                         'low_budget': probe['point']['remaining'] < 6})
    if not jobs:
        raise ValueError('empty intervention plan')
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'controls.json', entries)
    write_new(out/'plan.json', jobs)
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-checkpoint-coverage-v1', 'implementation': implementation(),
        'inputs': {name: sha(out/name) for name in ('controls.json', 'plan.json')},
        'external_inputs': external, 'cases': cases,
        'limits': {'rollout': len(jobs), 'model_call': 0},
        'budget_owner': 'recovery_checkpoint_coverage_v1', 'workers': 2,
        'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Exposed warm development cases; exhaustive reachable eligible points in '
                 'one fixed compiled layout, not all possible source boundaries. '
                 'Single intervention followed by unmonitored full source continuation. '
                 'Reused controls retain historical costs; no retry or new model request.'}))
    print(json.dumps({'prepared': True, 'cases': len(cases), 'new_rollouts': len(jobs),
                      'old_selected_probes': sum(p['old_selected'] for p in jobs),
                      'low_budget_probes': sum(p['low_budget'] for p in jobs), 'model_calls': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('implementation drift')
    for root, items in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in items.items():
            if sha(root/rel) != expected:
                raise ValueError('frozen input drift: '+rel)
    return m


def policy(probe):
    return {'kind': 'probe', 'checkpoint': probe['point']['index'],
            'action': probe['action'], 'max_model_calls': 0}


def label(probe):
    return f'probes/p{probe["point"]["index"]}/{probe["action"]}'


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    controls, plan = read(out/'controls.json'), read(out/'plan.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        def dispatch(probe):
            entry = controls[probe['case_id']]
            row = execute_one(out, m, entry['case'], label(probe), entry['program'], policy(probe), ledger)
            return probe['id'], row
        with ThreadPoolExecutor(max_workers=m['workers']) as pool:
            rows = dict(pool.map(dispatch, plan))
        write_new(out/'rows.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                      'rows_sha256': sha(out/'rows.json'), 'budget': ledger.summary()})


def report(out, destination):
    m = verify(out)
    terminal = read(out/'results.json')
    if terminal['manifest_sha256'] != m['sha256'] or terminal['rows_sha256'] != sha(out/'rows.json'):
        raise ValueError('terminal binding differs')
    execution = execution_audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['budget'] != budget or budget['unsettled'] or budget['consumed'] != m['limits']
            or execution['physical_attempts_verified'] != m['limits']['rollout']
            or len(list(out.rglob('*-job.json'))) != m['limits']['rollout']):
        raise ValueError('incomplete coverage')
    controls, plan, rows = read(out/'controls.json'), read(out/'plan.json'), read(out/'rows.json')
    if set(rows) != {p['id'] for p in plan}:
        raise ValueError('planned probe coverage differs')
    findings = []
    for probe in plan:
        entry, row = controls[probe['case_id']], rows[probe['id']]
        directory = out/label(probe)/probe['case_id']
        job = read(directory.parent/(directory.name+'-job.json'))
        if (job['program'] != entry['program'] or job['policy'] != policy(probe)
                or job['case']['seed'] != entry['case']['seed']
                or job['scenario_parameters'] != entry['case']['parameters']
                or row['result_path'] != (directory/'result.json').relative_to(out).as_posix()
                or row['result'] != read(directory/'result.json')
                or row['receipt'] != read(directory/'receipt.json')):
            raise ValueError('planned intervention differs from execution')
        control = copy.deepcopy(entry['control'])
        control['result_path'] = Path(os.path.relpath(PRIOR/control['result_path'], out)).as_posix()
        item, reason = sample(out, entry['case'], probe['action'], probe['point'], control, row, 'coverage')
        if item is not None:
            a = read((out/control['result_path']).parent/'actions.json')
            b = read(directory/'actions.json')
            if a[:probe['point']['step']] != b[:probe['point']['step']]:
                raise ValueError('exact physical prefix differs')
        findings.append({'id': probe['id'], 'case': probe['case_id'],
                         'cluster': entry['case']['cluster'], 'action': probe['action'],
                         'checkpoint': probe['point']['index'], 'remaining': probe['point']['remaining'],
                         'old_selected': probe['old_selected'], 'low_budget': probe['low_budget'],
                         'sample': item, 'excluded_reason': reason,
                         'control_success': control['result']['success'],
                         'probe_success': bool(row['valid'] and row['result']['success']),
                         'physical_steps': row['result'].get('env_steps') if row['result'] else None,
                         'queries': row['result'].get('public_state_queries') if row['result'] else None})
    summaries = {}
    for action in ('check', 'repair', 'refresh'):
        for group in ('all', 'old_selected', 'omitted', 'low_budget'):
            selected = [f for f in findings if f['action'] == action and
                        (group == 'all' or (group == 'omitted' and not f['old_selected'])
                         or (group in ('old_selected', 'low_budget') and f[group]))]
            valid = [f for f in selected if f['sample'] is not None]
            summaries[action+'/'+group] = {
                'attempts': len(selected), 'retained': len(valid), 'excluded': len(selected)-len(valid),
                'gains': sum(not f['control_success'] and f['probe_success'] for f in valid),
                'regressions': sum(f['control_success'] and not f['probe_success'] for f in valid),
                'positive_utility': sum(f['sample']['value'] > 0 for f in valid),
                'zero_utility': sum(f['sample']['value'] == 0 for f in valid),
                'negative_utility': sum(f['sample']['value'] < 0 for f in valid),
                'physical_steps': sum(f['physical_steps'] for f in selected) if all(f['physical_steps'] is not None for f in selected) else None,
                'queries': sum(f['queries'] for f in selected) if all(f['queries'] is not None for f in selected) else None}
    result = {'schema': 'recovery-checkpoint-coverage-audit-v1', 'audit_valid': True,
              'complete_valid': execution['invalid_executions'] == 0 and all(f['sample'] is not None for f in findings),
              'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'),
              'auditor_sha256': sha(__file__), 'execution_audit': execution,
              'new_native_attempts': m['limits']['rollout'], 'new_model_attempts': 0,
              'summaries': summaries, 'findings': findings, 'scope': m['scope'],
              'comparison_scope': 'Exhaustive bank versus old subset is not budget matched; '
                                  'overlapping strata are not additive. No transfer or fitted-controller claim.'}
    write_new(destination, result)
    print(json.dumps({'audit_valid': result['audit_valid'], 'complete_valid': result['complete_valid'],
                      'new_native_attempts': result['new_native_attempts'], 'summaries': summaries}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--run', action='store_true')
    group.add_argument('--report', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('coverage run must be inside repository runs')
    if args.run:
        run(out)
    elif args.report:
        report(out, args.report.resolve())
    else:
        prepare(out)


if __name__ == '__main__':
    main()
