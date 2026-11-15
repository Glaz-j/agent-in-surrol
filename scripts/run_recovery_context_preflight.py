"""Freeze, run and audit 24 native representation-control preflight episodes."""
import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, digest, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.adaptive_monitor.scenarios import STRONG, specification
from repro.recovery_search.engine import execute_one
from repro.recovery_search.execution_audit import audit as execution_audit
from repro.recovery_joint.compiler import application as baseline_application, body_digest
from repro.recovery_joint.evidence import paired_label
from repro.recovery_context import representation, learning, compiler
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation
from scripts.run_recovery_fixed_pool import published
from scripts.run_recovery_joint_pilot import verify as verify_pilot
from scripts.run_monitor_factorial import FIXED, pair_check

PILOT = ROOT/'runs/recovery-joint-pilot-v1-20261115'
AUDIT = ROOT/'results/recovery-joint-pilot-v1-20261115/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-context-preflight-v1.md'
ARMS = ('simple', *representation.MODES)
SEEDS = (1800, 1801)


def implementation():
    files = [Path(__file__).resolve(), *sorted((ROOT/'repro/recovery_context').glob('*.py')),
             *[ROOT/'repro/recovery_joint'/n for n in ('compiler.py', 'evidence.py', 'applicability.py', 'anchored.py')],
             ROOT/'repro/recovery_search/engine.py', ROOT/'repro/recovery_search/execution_audit.py']
    return {'native_base': native_implementation(),
            'context_preflight': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def training():
    manifest = verify_pilot(PILOT)
    proof, terminal = read(AUDIT), read(PILOT/'results.json')
    if (not proof['audit_valid'] or not proof['complete_valid']
            or proof['terminal_sha256'] != sha(PILOT/'results.json')
            or proof['manifest_sha256'] != manifest['sha256']):
        raise ValueError('completed audited pilot required')
    directory = PILOT/'learning/fixed_simple'
    record = read(directory/'record.json')
    samples, probes = read(directory/'samples.json'), read(directory/'probes.json')
    if (sha(directory/'record.json') != terminal['record_sha256']['fixed_simple']
            or digest(samples) != record['model']['samples_sha256']):
        raise ValueError('pilot simple-body training changed')
    base = read(PILOT/'objects.json')['base']
    body = base['pair']['repair_body']
    cases = {c['id']: c for c in manifest['cases'] if c['split'] == 'development'}
    apps = {i: read(PILOT/'applications/development/fixed_simple/none'/f'{i}.json') for i in range(3)}
    contexts = {i: representation.continuations(a['program']['candidate']['cells']) for i, a in apps.items()}
    rows = {mode: [] for mode in representation.MODES}
    if len(probes) != len(samples) or [p['sample'] for p in probes] != samples:
        raise ValueError('all original development samples required')
    for p in probes:
        case, sample, point = cases[p['case']], p['sample'], p['point']
        app = apps[case['program']]
        reconstructed, reason = paired_label(PILOT, case, app, body, point,
                                            record['controls'][p['case']], p['row'])
        if reason is not None or reconstructed != sample:
            raise ValueError('paired training label reconstruction differs')
        context = contexts[case['program']][point['index']]
        for mode in representation.MODES:
            rows[mode].append({**sample, 'representation_mode': mode,
                               'context_features': representation.features(point, mode, context),
                               'point_sha256': digest(point), 'continuation_sha256': digest(context)})
    external = [AUDIT, PROTOCOL, PILOT/'manifest.json', PILOT/'results.json', PILOT/'objects.json',
                directory/'record.json', directory/'samples.json', directory/'probes.json',
                *[PILOT/'applications/development/fixed_simple/none'/f'{i}.json' for i in range(3)],
                *[PILOT/'parents'/f'{i}.json' for i in range(3)]]
    return base, rows, external, proof


def seed_inventory():
    inventory = {}
    def check(node, key=''):
        if isinstance(node, dict):
            for k, v in node.items():
                check(v, k)
        elif isinstance(node, list):
            for v in node:
                check(v, key)
        elif 'seed' in key.lower() and type(node) is int and node in SEEDS:
            raise ValueError('preflight seed appears in a prior manifest')
    for path in sorted((ROOT/'runs').glob('*/manifest.json')):
        check(read(path))
        inventory[path.relative_to(ROOT).as_posix()] = sha(path)
    return inventory


def build_apps(parents, base, ref, rows):
    models = {mode: learning.fit(rows[mode], mode, body_digest(base['pair']['repair_body']))
              for mode in representation.MODES}
    apps = {arm: {} for arm in ARMS}
    for pid, parent in parents.items():
        apps['simple'][pid] = baseline_application(parent, base, ref, body=base['pair']['repair_body'],
            candidate_id='context_simple', fixed_monitor=base['pair']['monitor_expression'])
        for mode in representation.MODES:
            apps[mode][pid] = compiler.application(parent, base, ref, body=base['pair']['repair_body'],
                                                   model=models[mode], candidate_id='context_'+mode)
    return models, apps


def prepare(out):
    inventory = seed_inventory()
    base, rows, external, proof = training()
    parents = {i: read(PILOT/'parents'/f'{i}.json') for i in range(3)}
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    models, apps = build_apps(parents, base, ref, rows)
    cases = []
    for pid, parent in parents.items():
        spec = specification(STRONG, parent['task'], parent['max_episode_steps'])
        for seed in SEEDS:
            cases.append({'id': f'preflight-p{pid}-s{seed}-strong', 'split': 'development', 'program': pid,
                          'seed': seed, 'condition': spec['condition'], 'condition_group': 'strong',
                          'parameters': STRONG, 'cluster': f'p{pid}-s{seed}'})
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'fixture.json', {'base': base, 'rows': rows, 'ref': ref})
    write_new(out/'seed-inventory.json', inventory)
    for pid, parent in parents.items():
        write_new(out/'parents'/f'{pid}.json', parent)
    for mode, model in models.items():
        write_new(out/'models'/f'{mode}.json', model)
    for arm, group in apps.items():
        for pid, app in group.items():
            write_new(out/'applications'/arm/f'{pid}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-context-preflight-v1', 'implementation': implementation(), 'inputs': inputs,
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': cases, 'arms': list(ARMS), 'limits': {'rollout': 24, 'model_call': 0},
        'budget_owner': 'recovery_context_preflight_v1', 'watchdog_s': 180, 'model_timeout_s': 75,
        'inherited_costs': {'pilot_native': proof['paid_native_costs'], 'generation': proof['inherited_generation_cost']},
        'scope': 'Twenty-four native implementation/exploratory development episodes on two fresh seeds. '
                 'Reuses the same old development labels across three representation controls; no new body or model call. '
                 'Not ten-seed training, independent search, final 100 normal scenes or a transfer claim.'}))
    print(json.dumps({'prepared': True, 'native_attempts': 24, 'model_attempts': 0,
                      'training_samples_per_mode': {k: len(v) for k, v in rows.items()}}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('context preflight implementation drift')
    for root, bindings in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in bindings.items():
            if sha(root/rel) != expected:
                raise ValueError('context preflight input drift: '+rel)
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        rows = {}
        for arm in ARMS:
            group = {}
            for case in m['cases']:
                program = read(out/'applications'/arm/f'{case["program"]}.json')['program']
                row = execute_one(out, m, case, 'evaluation/'+arm, program, FIXED, ledger)
                group[case['id']] = row
                print(json.dumps({'arm': arm, 'case': case['id'], 'valid': row['valid'],
                                  'success': bool(row['valid'] and row['result']['success'])}), flush=True)
            rows[arm] = group
        write_new(out/'rows.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                      'rows_sha256': sha(out/'rows.json'), 'budget': ledger.summary()})


def report(out, destination):
    m = verify(out)
    terminal, rows, fixture = read(out/'results.json'), read(out/'rows.json'), read(out/'fixture.json')
    if terminal['manifest_sha256'] != m['sha256'] or terminal['rows_sha256'] != sha(out/'rows.json'):
        raise ValueError('context terminal binding differs')
    base, reconstructed_rows, _, _ = training()
    if base != fixture['base'] or reconstructed_rows != fixture['rows']:
        raise ValueError('context training reconstruction differs')
    parents = {i: read(out/'parents'/f'{i}.json') for i in range(3)}
    models, apps = build_apps(parents, base, fixture['ref'], reconstructed_rows)
    for mode, model in models.items():
        if model != read(out/'models'/f'{mode}.json'):
            raise ValueError('context fit reconstruction differs')
    for arm, group in apps.items():
        for pid, app in group.items():
            if app != read(out/'applications'/arm/f'{pid}.json'):
                raise ValueError('context compilation reconstruction differs')
    execution = execution_audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (budget != terminal['budget'] or budget['unsettled'] or budget['consumed'] != m['limits']
            or execution['physical_attempts_verified'] != 24 or len(list(out.rglob('*-job.json'))) != 24
            or set(rows) != set(ARMS) or any(set(rows[a]) != {c['id'] for c in m['cases']} for a in ARMS)):
        raise ValueError('context coverage/accounting differs')
    successes, events, comparisons = {}, [], []
    for arm in ARMS:
        successes[arm] = sum(r['valid'] and r['result']['success'] for r in rows[arm].values())
        for case in m['cases']:
            row = rows[arm][case['id']]
            directory = out/'evaluation'/arm/case['id']
            job = read(directory.parent/(case['id']+'-job.json'))
            if (job['program'] != apps[arm][case['program']]['program'] or job['policy'] != FIXED
                    or job['case']['seed'] != case['seed'] or job['scenario_parameters'] != case['parameters']
                    or row['result_path'] != (directory/'result.json').relative_to(out).as_posix()
                    or row['receipt'] != read(directory/'receipt.json')
                    or row['result'] != read(directory/'result.json') or row['valid'] != row['receipt']['valid']):
                raise ValueError('context native row binding differs')
            if not row['valid']:
                continue
            point, logged = None, None
            for message in read(directory/'native_runtime/messages.json'):
                if message.get('role') != 'tool':
                    continue
                for line in json.loads(message['content']).get('stdout', '').splitlines():
                    if line.startswith('EVOLUTION_CHECKPOINT '):
                        if logged is not None:
                            raise ValueError('context feature log lacks intervention')
                        point = json.loads(line.split(' ', 1)[1])
                    elif line.startswith('RECOVERY_CONTEXT '):
                        if point is None or logged is not None or arm == 'simple':
                            raise ValueError('unmatched context feature log')
                        logged = json.loads(line.split(' ', 1)[1])
                    elif line.startswith('EVOLUTION_INTERVENTION '):
                        event = json.loads(line.split(' ', 1)[1])
                        if point is None or not point['allowed']:
                            raise ValueError('context intervention lacks eligible checkpoint')
                        active = not bool(point['features'][0])
                        expected, error = active, 0.
                        if arm != 'simple':
                            if logged is None:
                                raise ValueError('learned intervention lacks feature log')
                            context = apps[arm][case['program']]['context_selector']['monitors'][point['index']]['context']
                            values = representation.features(point, arm, context)
                            if len(values) != len(logged['values']):
                                raise ValueError('logged context dimension differs')
                            error = max(abs(a-b) for a, b in zip(values, logged['values']))
                            if not all(math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12) for a, b in zip(values, logged['values'])):
                                raise ValueError('native context features differ from public checkpoint')
                            expected = learning.predict(models[arm], values, baseline_active=active)['intervene']
                            if logged['baseline_active'] != active or logged['decision'] != event['fired']:
                                raise ValueError('context logged decision differs from actual event')
                        events.append({'arm': arm, 'case': case['id'], 'checkpoint': point['index'],
                                       'feature_max_error': error, 'expected': expected, 'fired': event['fired'],
                                       'matches': expected == event['fired'], 'repair_steps': event['steps']})
                        logged = None
            if logged is not None:
                raise ValueError('trailing context log lacks intervention')
            simple = rows['simple'][case['id']]
            if simple['valid']:
                pair_check(simple['result'], row['result'])
                comparisons.append({'arm': arm, 'case': case['id'],
                                    'simple_success': simple['result']['success'], 'arm_success': row['result']['success'],
                                    'same_actions': sha(directory/'actions.json') == sha((out/simple['result_path']).parent/'actions.json')})
    valid = (execution['invalid_executions'] == 0 and all(e['matches'] for e in events)
             and {e['arm'] for e in events} == set(ARMS))
    result = {'schema': 'recovery-context-preflight-audit-v1', 'audit_valid': True, 'complete_valid': valid,
              'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'),
              'auditor_sha256': sha(__file__), 'execution_audit': execution, 'events': events,
              'successes': successes, 'cases_per_arm': 6, 'comparisons': comparisons,
              'new_native_attempts': 24, 'new_model_attempts': 0, 'inherited_costs': m['inherited_costs'],
              'scope': m['scope']}
    write_new(destination, result)
    print(json.dumps({'complete_valid': valid, 'successes': successes, 'events_checked': len(events)}))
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
