"""Native parity test for a compiled effect-tree monitor and multistep body."""
import argparse
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_search.engine import execute_one
from repro.recovery_search.execution_audit import audit as execution_audit
from repro.recovery_joint.applicability import fit, predict
from repro.recovery_joint.compiler import application, body_digest
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation
from scripts.run_recovery_fixed_pool import published
from scripts.run_monitor_factorial import FIXED, pair_check

PRIOR = ROOT/'runs/adaptive-monitor-factorial-v1-20261112'
BASE_PLANS = ROOT/'runs/recovery-winner-ablation-historical-v1-20261115/plans.json'
PROTOCOL = ROOT/'docs/recovery-joint-runtime-preflight-v1.md'
BODY = '''if result is None or target is None or budget < 2:
    return result
robo.set_gripper(close=gripper < 0, arm=arm, steps=1)
state = robo.state(arm=arm)
if state.steps_left > 0 and not state.terminated and not state.truncated:
    result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=1)
return result'''


def implementation():
    files = [Path(__file__).resolve(), ROOT/'repro/recovery_joint/__init__.py',
             ROOT/'repro/recovery_joint/applicability.py', ROOT/'repro/recovery_joint/compiler.py',
             ROOT/'repro/recovery_search/engine.py', ROOT/'repro/recovery_search/execution_audit.py']
    return {'native_base': native_implementation(),
            'joint_preflight': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def synthetic_fixture():
    ranges = ((0., 1.), (0., 2.), (0., 10.), (0., 1.), (0., 1.), (0., 1.), (0., 1.), (.5, 1.))
    samples = []
    for cluster in range(3):
        for index, features in enumerate(itertools.product(*ranges)):
            samples.append({'id': f'synthetic-{cluster}-{index}', 'cluster': f'synthetic-{cluster}',
                            'body_sha256': body_digest(BODY), 'action': 'check', 'probe_monitor': 'True',
                            'continuation_policy': 'none', 'features': [*features, 0.],
                            'value': 1. if not features[0] else -1.,
                            'evidence_sha256': digest({'synthetic': True, 'features': features, 'cluster': cluster})})
    model = fit(samples, body_digest(BODY))
    if model['tree']['kind'] != 'split' or model['tree']['feature'] != 0:
        raise ValueError('fixture did not recover the known reached predicate')
    if any(predict(model, s['features'])['intervene'] != (not s['features'][0]) for s in samples):
        raise ValueError('synthetic predicate differs')
    return {'synthetic': True, 'scope': 'Artificial compiler fixture, not paid robot evidence.',
            'body': BODY, 'samples': samples, 'model': model}


def prepare(out):
    prior_m = verify_seal(read(PRIOR/'manifest.json'))
    cases = [c for c in prior_m['cases'] if c['split'] == 'development' and
             (c['program'], c['condition_group']) in ((0, 'mixed'), (2, 'strong'))]
    if len(cases) != 2 or any(c['seed'] != 1300 for c in cases):
        raise ValueError('expected two exposed development cases')
    base = read(BASE_PLANS)['actions_simple']['candidate']
    fixture = synthetic_fixture()
    external = {p.relative_to(ROOT).as_posix(): sha(p) for p in (BASE_PLANS, PROTOCOL, PRIOR/'manifest.json')}
    apps = {}
    for c in cases:
        pid = c['program']
        pp = PRIOR/'parents'/f'{pid}.json'
        parent = read(pp)
        external[pp.relative_to(ROOT).as_posix()] = sha(pp)
        ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
        apps['fixed', pid] = application(parent, base, ref, body=BODY,
                                        candidate_id='preflight_fixed', fixed_monitor='not result.reached')
        apps['learned', pid] = application(parent, base, ref, body=BODY,
                                          candidate_id='preflight_learned', model=fixture['model'])
        left, right = apps['fixed', pid], apps['learned', pid]
        if (left['program']['candidate']['cells'][1:] != right['program']['candidate']['cells'][1:]
                or left['layout'] != right['layout'] or left['policy_edits'] != right['policy_edits']):
            raise ValueError('predicate comparison changed source actions/layout')
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'fixture.json', fixture)
    for (arm, pid), app in apps.items():
        write_new(out/'applications'/arm/f'{pid}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))}
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-joint-runtime-preflight-v1', 'implementation': implementation(),
        'inputs': inputs, 'external_inputs': external, 'cases': cases, 'arms': ['fixed', 'learned'],
        'limits': {'rollout': 4, 'model_call': 0}, 'budget_owner': 'recovery_joint_runtime_preflight_v1',
        'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Native compiler/predicate validation on exposed scenes with synthetic training labels; '
                 'four paid attempts, zero model requests, no retries. Not algorithm or transfer evidence.'}))
    print(json.dumps({'prepared': True, 'native_attempts': 4, 'model_attempts': 0, 'synthetic_training': True}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('preflight implementation differs')
    for root, entries in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in entries.items():
            if sha(root/rel) != expected:
                raise ValueError('frozen preflight input differs: '+rel)
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        rows = {}
        for arm in m['arms']:
            rows[arm] = {}
            for c in m['cases']:
                program = read(out/'applications'/arm/f'{c["program"]}.json')['program']
                rows[arm][c['id']] = execute_one(out, m, c, 'evaluation/'+arm, program, FIXED, ledger)
        write_new(out/'rows.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                      'rows_sha256': sha(out/'rows.json'), 'budget': ledger.summary()})


def report(out, destination):
    m = verify(out)
    terminal, rows = read(out/'results.json'), read(out/'rows.json')
    if terminal['manifest_sha256'] != m['sha256'] or terminal['rows_sha256'] != sha(out/'rows.json'):
        raise ValueError('terminal binding differs')
    execution = execution_audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (budget != terminal['budget'] or budget['unsettled'] or budget['consumed'] != m['limits']
            or execution['physical_attempts_verified'] != 4 or len(list(out.rglob('*-job.json'))) != 4):
        raise ValueError('incomplete native preflight')
    if set(rows) != set(m['arms']) or any(set(rows[a]) != {c['id'] for c in m['cases']} for a in m['arms']):
        raise ValueError('preflight case coverage differs')
    model = read(out/'fixture.json')['model']
    differences, events = [], []
    for c in m['cases']:
        cid = c['id']
        for arm in m['arms']:
            row = rows[arm][cid]
            d = out/'evaluation'/arm/cid
            job = read(d.parent/(cid+'-job.json'))
            if (job['program'] != read(out/'applications'/arm/f'{c["program"]}.json')['program']
                    or job['policy'] != FIXED or job['case']['seed'] != c['seed']
                    or job['scenario_parameters'] != c['parameters']
                    or row['result_path'] != (d/'result.json').relative_to(out).as_posix()
                    or row['result'] != read(d/'result.json') or row['receipt'] != read(d/'receipt.json')
                    or row['valid'] != row['receipt']['valid']):
                raise ValueError('planned native application differs')
            checkpoint = None
            for msg in read(d/'native_runtime/messages.json'):
                if msg.get('role') != 'tool':
                    continue
                for line in json.loads(msg['content']).get('stdout', '').splitlines():
                    if line.startswith('EVOLUTION_CHECKPOINT '):
                        checkpoint = json.loads(line.split(' ', 1)[1])
                    elif line.startswith('EVOLUTION_INTERVENTION '):
                        event = json.loads(line.split(' ', 1)[1])
                        if checkpoint is None:
                            raise ValueError('intervention without preceding checkpoint')
                        predicted = predict(model, checkpoint['features'])
                        expected = not bool(checkpoint['features'][0])
                        matches = predicted['supported'] and predicted['intervene'] == expected == event['fired']
                        events.append({'arm': arm, 'case': cid, 'checkpoint': checkpoint['index'],
                                       'expected': expected, 'predicted': predicted, 'event': event,
                                       'matches': matches})
        left, right = rows['fixed'][cid], rows['learned'][cid]
        if not left['valid'] or not right['valid']:
            differences.append({'case': cid, 'field': 'invalid_execution'})
            continue
        pair_check(left['result'], right['result'])
        for key in ('success', 'env_steps', 'public_state_queries'):
            if left['result'][key] != right['result'][key]:
                differences.append({'case': cid, 'field': key})
        for name in ('actions.json', 'final_state.json'):
            if sha((out/left['result_path']).parent/name) != sha((out/right['result_path']).parent/name):
                differences.append({'case': cid, 'field': name})
    both_branches = {e['event']['fired'] for e in events} == {True, False}
    physical_recovery = any(e['event']['steps'] >= 2 for e in events)
    passed = (execution['invalid_executions'] == 0 and not differences and events
              and all(e['matches'] for e in events) and both_branches and physical_recovery)
    result = {'schema': 'recovery-joint-runtime-preflight-audit-v1', 'audit_valid': True,
              'complete_valid': bool(passed), 'passed': bool(passed), 'manifest_sha256': m['sha256'],
              'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
              'execution_audit': execution, 'physical_differences': differences, 'predicate_events': events,
              'both_predicate_branches_observed': both_branches, 'two_step_recovery_observed': physical_recovery,
              'new_native_attempts': 4, 'new_model_attempts': 0, 'scope': m['scope']}
    write_new(destination, result)
    print(json.dumps({k: result[k] for k in ('passed', 'physical_differences', 'both_predicate_branches_observed', 'two_step_recovery_observed')}))
    return 0 if passed else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--run', action='store_true')
    group.add_argument('--report', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('preflight must be inside repository runs')
    if args.run:
        run(out)
    elif args.report:
        return report(out, args.report.resolve())
    else:
        prepare(out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
