"""Six paid, post-hoc calibration replays for the context-support correction."""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_search.engine import execute_one
from repro.recovery_search.execution_audit import audit as execution_audit
from repro.recovery_joint import anchored
from repro.recovery_joint.compiler import application
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation
from scripts.run_recovery_fixed_pool import published
from scripts.run_monitor_factorial import FIXED, pair_check

PILOT = ROOT/'runs/recovery-joint-pilot-v1-20261115'
PROTOCOL = ROOT/'docs/recovery-anchored-context-v1.md'
ARMS = ('simple', 'fixed', 'joint')


def implementation():
    files = [Path(__file__).resolve(), ROOT/'repro/recovery_search/engine.py',
             ROOT/'repro/recovery_search/execution_audit.py',
             *[ROOT/'repro/recovery_joint'/n for n in
               ('__init__.py', 'anchored.py', 'applicability.py', 'compiler.py', 'portfolio.py')]]
    return {'native_base': native_implementation(),
            'anchored_diagnostic': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prepare(out):
    prior = verify_seal(read(PILOT/'manifest.json'))
    cases = [c for c in prior['cases'] if c['split'] == 'calibration' and c['program'] == 0]
    if len(cases) != 2 or {c['condition_group'] for c in cases} != {'clean', 'strong'}:
        raise ValueError('expected both exposed source-zero calibration cases')
    objects = read(PILOT/'objects.json')
    base = objects['base']
    parent = read(PILOT/'parents/0.json')
    external = [PILOT/'manifest.json', PILOT/'objects.json', PILOT/'parents/0.json', PROTOCOL]
    entries, samples = [], {}
    for body in objects['bodies']:
        name = body['id']
        mp, sp = PILOT/'learning'/name/'model.json', PILOT/'learning'/name/'samples.json'
        model, rows = read(mp), read(sp)
        entries.append({'id': name, 'body': body['body'], 'model': model,
                        'support': anchored.build_support(model, rows)})
        samples[name] = rows
        external.extend((mp, sp))
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = {'simple': application(parent, base, ref, body=base['pair']['repair_body'],
                                 candidate_id='anchor_simple', fixed_monitor=base['pair']['monitor_expression'])}
    libraries = {'fixed': [e for e in entries if e['id'].startswith('fixed_')], 'joint': entries}
    for name, library in libraries.items():
        apps[name] = anchored.compile_portfolio(parent, base, ref, library,
                                               baseline_id='fixed_simple', candidate_id='anchor_'+name)
        if (apps[name]['program']['candidate']['cells'][1:] != apps['simple']['program']['candidate']['cells'][1:]
                or apps[name]['layout'] != apps['simple']['layout']):
            raise ValueError('diagnostic altered source suffix or layout')
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'fixture.json', {'base': base, 'parent': parent, 'ref': ref,
                                  'libraries': libraries, 'samples': samples})
    for arm, app in apps.items():
        write_new(out/'applications'/arm/'0.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))}
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-anchored-runtime-diagnostic-v1', 'implementation': implementation(),
        'inputs': inputs, 'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': cases, 'arms': list(ARMS), 'limits': {'rollout': 6, 'model_call': 0},
        'budget_owner': 'recovery_anchored_runtime_diagnostic_v1', 'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Post-hoc mechanism diagnostic on two exposed calibration failures; no fresh transfer claim. '
                 'Reuses pilot training and initial generation costs; no new model calls or retries. '
                 'Pilot training native provenance still requires its separate complete audit.'}))
    print(json.dumps({'prepared': True, 'native_attempts': 6, 'model_attempts': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('diagnostic implementation changed')
    for root, paths in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in paths.items():
            if sha(root/rel) != expected:
                raise ValueError('frozen diagnostic input changed: '+rel)
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        rows = {}
        for arm in ARMS:
            program = read(out/'applications'/arm/'0.json')['program']
            rows[arm] = {c['id']: execute_one(out, m, c, 'evaluation/'+arm, program, FIXED, ledger)
                         for c in m['cases']}
        write_new(out/'rows.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                      'rows_sha256': sha(out/'rows.json'), 'budget': ledger.summary()})


def public_context(features):
    remaining = features[6]*50
    return {'result': SimpleNamespace(reached=bool(features[0]), steps_used=features[1]*10,
                                     final_dist=features[2]*.01*5, terminated=False, truncated=False),
            'previous': SimpleNamespace(holding=bool(features[4]), steps_left=remaining+features[5]*50),
            'state': SimpleNamespace(world_scale=5., n_arms=int(features[7]*2), arm=0,
                                     terminated=False, truncated=False),
            'gripper': -1 if features[3] else 1, 'cap': 10, 'budget': remaining, 'arm': 0,
            'target': [0., 0., 0.]}


def report(out, destination):
    m = verify(out)
    terminal, rows, fixture = read(out/'results.json'), read(out/'rows.json'), read(out/'fixture.json')
    if terminal['manifest_sha256'] != m['sha256'] or terminal['rows_sha256'] != sha(out/'rows.json'):
        raise ValueError('terminal binding differs')
    execution = execution_audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (budget != terminal['budget'] or budget['unsettled'] or budget['consumed'] != m['limits']
            or execution['physical_attempts_verified'] != 6 or len(list(out.rglob('*-job.json'))) != 6):
        raise ValueError('incomplete diagnostic accounting')
    if set(rows) != set(ARMS) or any(set(rows[a]) != {c['id'] for c in m['cases']} for a in ARMS):
        raise ValueError('diagnostic coverage differs')
    for arm, library in fixture['libraries'].items():
        for e in library:
            if anchored.build_support(e['model'], fixture['samples'][e['id']]) != e['support']:
                raise ValueError('support reconstruction differs')
        app = anchored.compile_portfolio(fixture['parent'], fixture['base'], fixture['ref'], library,
                                         baseline_id='fixed_simple', candidate_id='anchor_'+arm)
        if app != read(out/'applications'/arm/'0.json'):
            raise ValueError('compiled application differs')
    simple = application(fixture['parent'], fixture['base'], fixture['ref'],
                         body=fixture['base']['pair']['repair_body'], candidate_id='anchor_simple',
                         fixed_monitor=fixture['base']['pair']['monitor_expression'])
    if simple != read(out/'applications/simple/0.json'):
        raise ValueError('baseline application differs')
    events, comparisons, successes = [], [], {}
    for arm in ARMS:
        successes[arm] = sum(r['valid'] and r['result']['success'] for r in rows[arm].values())
        for c in m['cases']:
            cid = c['id']
            row = rows[arm][cid]
            d = out/'evaluation'/arm/cid
            job = read(d.parent/(cid+'-job.json'))
            if (job['program'] != read(out/'applications'/arm/'0.json')['program']
                    or job['policy'] != FIXED or job['case']['seed'] != c['seed']
                    or job['scenario_parameters'] != c['parameters']
                    or row['result_path'] != (d/'result.json').relative_to(out).as_posix()
                    or row['result'] != read(d/'result.json') or row['receipt'] != read(d/'receipt.json')
                    or row['valid'] != row['receipt']['valid']):
                raise ValueError('native job/row binding differs')
            if not row['valid']:
                continue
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
                            raise ValueError('event without checkpoint')
                        x = checkpoint['features']
                        active = bool(eval(fixture['base']['pair']['monitor_expression'],
                                           {'__builtins__': {'bool': bool, 'min': min, 'max': max, 'float': float}},
                                           public_context(x)))
                        chosen = ('fixed_simple' if active else None) if arm == 'simple' else anchored.choose(
                            fixture['libraries'][arm], x, baseline_id='fixed_simple', baseline_active=active)
                        events.append({'arm': arm, 'case': cid, 'checkpoint': checkpoint['index'],
                                       'chosen': chosen, 'fired': event['fired'], 'steps': event['steps'],
                                       'matches': event['fired'] == (chosen is not None)})
            base_row = rows['simple'][cid]
            if base_row['valid']:
                pair_check(base_row['result'], row['result'])
                bd = (out/base_row['result_path']).parent
                comparisons.append({'arm': arm, 'case': cid,
                                    'same_physical_actions_as_simple': sha(d/'actions.json') == sha(bd/'actions.json'),
                                    'same_final_state_as_simple': sha(d/'final_state.json') == sha(bd/'final_state.json')})
    valid = execution['invalid_executions'] == 0 and bool(events) and all(e['matches'] for e in events)
    result = {'schema': 'recovery-anchored-runtime-diagnostic-audit-v1', 'audit_valid': True,
              'complete_valid': bool(valid), 'manifest_sha256': m['sha256'],
              'terminal_sha256': sha(out/'results.json'), 'execution_audit': execution,
              'successes': successes, 'cases_per_arm': 2, 'events': events, 'comparisons': comparisons,
              'mechanism_repaired': bool(valid and all(v == 2 for v in successes.values())),
              'new_native_attempts': 6, 'new_model_attempts': 0, 'scope': m['scope']}
    write_new(destination, result)
    print(json.dumps({k: result[k] for k in ('complete_valid', 'successes', 'mechanism_repaired')}))
    return 0 if valid else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--run', action='store_true')
    group.add_argument('--report', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('diagnostic must be inside repository runs')
    if args.run:
        run(out)
    elif args.report:
        return report(out, args.report.resolve())
    else:
        prepare(out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
