"""Post-hoc, three-case native diagnostic of omitted positive intervention sites."""
import argparse
import copy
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
from scripts.run_monitor_factorial import points, sample
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation
from scripts.run_recovery_fixed_pool import published

PRIOR = ROOT/'runs/adaptive-monitor-factorial-v1-20261112'
PID = 'random_search/bounded_completion_release_first'
OLD_AUDIT = ROOT/'results/adaptive-monitor-factorial-v1-20261112/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-missed-probe-diagnostic-v1.md'


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'repro/recovery_search/engine.py',
             ROOT/'repro/recovery_search/execution_audit.py', ROOT/'scripts/run_monitor_factorial.py']
    return {'native_base': native_implementation(),
            'diagnostic': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def fired_events(directory):
    checkpoint = None
    events = []
    for message in read(directory/'native_runtime/messages.json'):
        if message.get('role') != 'tool':
            continue
        for line in json.loads(message['content']).get('stdout', '').splitlines():
            if line.startswith('EVOLUTION_CHECKPOINT '):
                checkpoint = json.loads(line.split(' ', 1)[1])
            elif line.startswith('EVOLUTION_INTERVENTION '):
                event = json.loads(line.split(' ', 1)[1])
                if event['steps'] > 0:
                    if checkpoint is None:
                        raise ValueError('intervention without checkpoint')
                    events.append({'checkpoint': checkpoint, 'event': event})
    return events


def prepare(out):
    old_audit = read(OLD_AUDIT)
    prior_m = verify_seal(read(PRIOR/'manifest.json'))
    if (not old_audit['audit_valid'] or not old_audit['complete_valid']
            or old_audit['manifest_sha256'] != prior_m['sha256']
            or old_audit['results_sha256'] != sha(PRIOR/'results.json')):
        raise ValueError('complete matching historical audit required')
    record_path = PRIOR/'learning'/PID/'record.json'
    plan_path = PRIOR/'learning'/PID/'warm/probe-plan.json'
    record, plan = read(record_path), read(plan_path)
    external = {p.relative_to(ROOT).as_posix(): sha(p) for p in
                (OLD_AUDIT, PRIOR/'manifest.json', PRIOR/'results.json', record_path, plan_path, PROTOCOL)}
    selected = []
    for case in prior_m['cases']:
        if case['split'] != 'development':
            continue
        cid = case['id']
        control, fixed = record['none'][cid], record['fixed'][cid]
        if not (control['valid'] and fixed['valid']):
            raise ValueError('invalid historical warm evidence')
        if control['result']['success'] or not fixed['result']['success']:
            continue
        directories = []
        for row in (control, fixed):
            path = PRIOR/row['result_path']
            if read(path) != row['result'] or sha(path) != row['receipt']['result_sha256']:
                raise ValueError('historical result binding differs')
            external[path.relative_to(ROOT).as_posix()] = sha(path)
            directory = path.parent
            directories.append(directory)
            for rel, expected in row['result']['evidence_sha256'].items():
                path = directory/rel
                if sha(path) != expected:
                    raise ValueError('historical evidence drift')
                external[path.relative_to(ROOT).as_posix()] = expected
            receipt = directory/'receipt.json'
            if read(receipt) != row['receipt']:
                raise ValueError('historical receipt differs')
            external[receipt.relative_to(ROOT).as_posix()] = sha(receipt)
        event = fired_events(directories[1])[0]
        index = event['checkpoint']['index']
        point = next(p for p in points(PRIOR, control) if p['index'] == index)
        omitted = [p['index'] for p in plan['selected'][cid]]
        if index in omitted or point['step'] != event['checkpoint']['step']:
            raise ValueError('expected omitted first physical intervention')
        left, right = [read(d/'actions.json') for d in directories]
        if left[:point['step']] != right[:point['step']]:
            raise ValueError('pre-intervention physical prefix differs')
        selected.append({'case': case, 'point': point, 'control': control,
                         'fixed': fixed, 'fixed_first_physical_intervention': event,
                         'old_selected_checkpoints': omitted,
                         'program': read(directories[0]/'program.json')})
    if len(selected) != 3:
        raise ValueError('expected all three historical warm gains')
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'selected.json', selected)
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-missed-probe-diagnostic-v1', 'implementation': implementation(),
        'inputs': {'selected.json': sha(out/'selected.json')}, 'external_inputs': external,
        'cases': [s['case'] for s in selected], 'budget_owner': 'recovery_missed_probe_diagnostic_v1',
        'limits': {'rollout': 3, 'model_call': 0}, 'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Post-hoc targeted diagnostic on exposed training scenes, not an independent test. '
                 'Same compiled winner; one check at each omitted site and continue at all other sites. '
                 'No new model calls, no retry, no within-episode reset. Historical controls are reused '
                 'with original provenance and are not counted as newly executed episodes.'}))
    print(json.dumps({'prepared': True, 'cases': len(selected), 'new_rollout_limit': 3, 'model_limit': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('implementation drift')
    for root, items in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in items.items():
            if sha(root/rel) != expected:
                raise ValueError('frozen evidence drift: ' + rel)
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        rows = {}
        for entry in read(out/'selected.json'):
            policy = {'kind': 'probe', 'checkpoint': entry['point']['index'], 'action': 'check', 'max_model_calls': 0}
            rows[entry['case']['id']] = execute_one(out, m, entry['case'], 'probes', entry['program'], policy, ledger)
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
            or execution['physical_attempts_verified'] != 3
            or len(list(out.rglob('*-job.json'))) != 3):
        raise ValueError('incomplete diagnostic coverage')
    rows, findings = read(out/'rows.json'), []
    selected = read(out/'selected.json')
    if set(rows) != {s['case']['id'] for s in selected}:
        raise ValueError('case coverage differs')
    for entry in selected:
        cid = entry['case']['id']
        row = rows[cid]
        directory = out/'probes'/cid
        job = read(directory.parent/(cid+'-job.json'))
        policy = {'kind': 'probe', 'checkpoint': entry['point']['index'], 'action': 'check', 'max_model_calls': 0}
        if (job['program'] != entry['program'] or job['policy'] != policy
                or row['result_path'] != (directory/'result.json').relative_to(out).as_posix()
                or row['result'] != read(directory/'result.json') or row['receipt'] != read(directory/'receipt.json')):
            raise ValueError('planned isolated intervention differs from execution')
        control = copy.deepcopy(entry['control'])
        control['result_path'] = Path(os.path.relpath(PRIOR/control['result_path'], out)).as_posix()
        item, reason = sample(out, entry['case'], 'check', entry['point'], control, row, 'missed_checkpoint')
        if item is not None:
            a = read((out/control['result_path']).parent/'actions.json')
            b = read(directory/'actions.json')
            if a[:entry['point']['step']] != b[:entry['point']['step']]:
                raise ValueError('exact physical prefix differs')
        findings.append({'case': cid, 'task': entry['program']['task'], 'sample': item,
                         'excluded_reason': reason, 'old_selected_checkpoints': entry['old_selected_checkpoints'],
                         'new_checkpoint': entry['point']['index'],
                         'control_success': entry['control']['result']['success'],
                         'fixed_success': entry['fixed']['result']['success'],
                         'isolated_success': bool(row['valid'] and row['result']['success']),
                         'isolated_physical_steps': row['result'].get('env_steps') if row['result'] else None})
    result = {'schema': 'recovery-missed-probe-diagnostic-audit-v1', 'audit_valid': True,
              'complete_valid': execution['invalid_executions'] == 0 and all(f['sample'] is not None for f in findings),
              'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'),
              'auditor_sha256': sha(__file__), 'findings': findings, 'execution_audit': execution,
              'new_native_attempts': 3, 'new_model_attempts': 0, 'scope': m['scope']}
    write_new(destination, result)
    print(json.dumps({'audit_valid': result['audit_valid'], 'complete_valid': result['complete_valid'],
                      'isolated_successes': sum(f['isolated_success'] for f in findings),
                      'new_native_attempts': 3, 'new_model_attempts': 0}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group()
    g.add_argument('--run', action='store_true')
    g.add_argument('--report', type=Path)
    args = p.parse_args()
    out = args.out.resolve()
    if args.run:
        run(out)
    elif args.report:
        report(out, args.report)
    else:
        prepare(out)


if __name__ == '__main__':
    main()
