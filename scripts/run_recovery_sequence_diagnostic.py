"""Frozen 2x4 recovery-sequence diagnostic on two exposed development scenes."""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_joint import engine
from repro.recovery_sequence.compiler import application
from repro.recovery_search.execution_audit import audit as execution_audit
from scripts.run_monitor_factorial import FIXED, points
from scripts.run_recovery_fixed_pool import published
from scripts.run_recovery_refined_body_prefix import verify as verify_prefix, implementation as prefix_implementation
from scripts.report_recovery_joint_pilot import verify_matrix
from scripts.report_monitor_factorial import need, pair_check

PREFIX = ROOT/'runs/recovery-refined-body-prefix-v1-20261115'
PROTOCOL = ROOT/'docs/recovery-sequence-diagnostic-v1.md'
ARMS = ('none', 'early', 'late_simple', 'both_simple', 'late_matched', 'both_matched', 'late_unfed', 'both_unfed')


def implementation():
    paths = [Path(__file__).resolve(), *sorted((ROOT/'repro/recovery_sequence').glob('*.py'))]
    return {'frozen_prefix': prefix_implementation(), 'sequence_diagnostic': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def schedules(objects):
    body = {b['id']: b for b in objects['bodies']}
    if (body['matched_1']['proposal_id'] != 'held_delivery_tracked_offset_servo_v2'
            or body['unfed_0']['proposal_id'] != 'live_carried_link_delivery_trim_v2'):
        raise ValueError('diagnostic requires the prespecified held-delivery bodies')
    simple = body['fixed_simple']['body']
    result = {'none': {}, 'early': {1: simple}}
    for name, identifier in (('simple', 'fixed_simple'), ('matched', 'matched_1'), ('unfed', 'unfed_0')):
        result['late_'+name] = {3: body[identifier]['body']}
        result['both_'+name] = {1: simple, 3: body[identifier]['body']}
    return {name: result[name] for name in ARMS}


def prepare(out):
    prefix_manifest = verify_prefix(PREFIX)
    published(PREFIX, 'manifest.json')
    objects = read(PREFIX/'objects.json')
    planned = schedules(objects)
    cases = []
    for seed in (1802, 1803):
        matching = [c for c in prefix_manifest['cases'] if c['phase'] == 'prefix' and c['program'] == 0 and c['seed'] == seed]
        if len(matching) != 1:
            raise ValueError('exact exposed development cases required')
        case = copy.deepcopy(matching[0])
        case.update(id=f'sequence-p0-s{seed}-mixed', split='diagnostic', phase='diagnostic')
        cases.append(case)
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    parent = read(PREFIX/'parents/0.json')
    # Compile every arm before reserving any physical attempt.
    apps = {arm: application(parent, objects['base'], ref, schedule, candidate_id='sequence_'+arm)
            for arm, schedule in planned.items()}
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'objects.json', objects)
    write_new(out/'parents/0.json', parent)
    write_new(out/'schedules.json', {arm: {str(k): v for k, v in schedule.items()} for arm, schedule in planned.items()})
    for arm, app in apps.items():
        write_new(out/'prepared'/f'{arm}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    external = [PROTOCOL, PREFIX/'manifest.json', PREFIX/'objects.json', PREFIX/'parents/0.json']
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-sequence-diagnostic-v1', 'implementation': implementation(), 'inputs': inputs,
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external}, 'cases': cases, 'arms': list(ARMS),
        'ref': ref, 'limits': {'rollout': len(cases)*len(ARMS), 'model_call': 0}, 'budget_owner': 'recovery_sequence_diagnostic_v1',
        'workers': 2, 'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Post-hoc mechanism diagnostic on exposed development seeds 1802 and 1803. '
                 'Two early-intervention conditions crossed with four late-intervention conditions. '
                 'Unchanged generated bodies, physical horizon, source actions and two-repair ceiling. '
                 'Shared fixed observations at every eligible boundary. No model calls, fitting, final-test access, '
                 'transfer claim or admission to the separate ten-seed extension.'}))
    print(json.dumps({'prepared': True, 'native_attempts': len(cases)*len(ARMS), 'model_calls': 0, 'exposed_development_cases': len(cases)}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('sequence diagnostic implementation drift')
    for root, bindings in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in bindings.items():
            if sha(root/rel) != expected:
                raise ValueError('sequence diagnostic input drift: '+rel)
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        for arm in ARMS:
            engine.matrix(out, m, m['cases'], 'diagnostic/'+arm, {0: read(out/'prepared'/f'{arm}.json')}, FIXED, ledger)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'matrix_sha256': {arm: sha(out/'matrices/diagnostic'/f'{arm}.json') for arm in ARMS}, 'budget': ledger.summary()})


def analyze(out):
    m, terminal = verify(out), read(out/'results.json')
    need(terminal['status'] == 'finished' and terminal['manifest_sha256'] == m['sha256'], 'diagnostic terminal differs')
    objects, parent = read(out/'objects.json'), read(out/'parents/0.json')
    plan = schedules(objects)
    need(read(out/'schedules.json') == {a: {str(k): v for k, v in s.items()} for a, s in plan.items()}, 'schedule differs')
    need(set(terminal['matrix_sha256']) == set(ARMS), 'arm coverage differs')
    execution = execution_audit(out, implementation())
    episodes = {e['path']: e for e in execution['episode_rows']}
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget == terminal['budget'] and not budget['unsettled'] and budget['consumed'] == m['limits'], 'attempt accounting differs')
    need(len(episodes) == len(list(out.rglob('*-job.json'))) == m['limits']['rollout'], 'native coverage differs')
    matrices, covered, events = {}, set(), {}
    for arm in ARMS:
        app = application(parent, objects['base'], m['ref'], plan[arm], candidate_id='sequence_'+arm)
        need(app == read(out/'prepared'/f'{arm}.json'), 'diagnostic compiled controller differs')
        path = out/'matrices/diagnostic'/f'{arm}.json'
        need(sha(path) == terminal['matrix_sha256'][arm], 'diagnostic matrix changed')
        rows = matrices[arm] = verify_matrix(out, 'diagnostic/'+arm, m['cases'], {0: app}, FIXED, episodes, covered)
        events[arm] = []
        for cid, row in rows.items():
            if not row['valid']:
                continue
            point = None
            directory = (out/row['result_path']).parent
            for message in read(directory/'native_runtime/messages.json'):
                if message.get('role') != 'tool':
                    continue
                for line in json.loads(message['content']).get('stdout', '').splitlines():
                    if line.startswith('EVOLUTION_CHECKPOINT '):
                        point = json.loads(line.split(' ', 1)[1])
                    elif line.startswith('EVOLUTION_INTERVENTION '):
                        event = json.loads(line.split(' ', 1)[1])
                        need(point is not None and point['allowed'], 'intervention lacks eligible checkpoint')
                        expected = point['index'] in plan[arm]
                        need(event['action'] == 'check' and event['fired'] == expected, 'scheduled trigger differs')
                        need(event['repair_invoked'] == expected, 'scheduled repair not invoked')
                        events[arm].append({'case': cid, 'checkpoint': point['index'], 'fired': event['fired'], 'steps': event['steps']})
                        point = None
    need(covered == set(episodes), 'unaccounted diagnostic attempt')
    pairs = [('none', 'early', 1)]
    pairs += [('none', 'late_'+name, 3) for name in ('simple', 'matched', 'unfed')]
    pairs += [('early', 'both_'+name, 3) for name in ('simple', 'matched', 'unfed')]
    prefixes = []
    for left, right, index in pairs:
        for case in m['cases']:
            cid = case['id']
            a, b = matrices[left][cid], matrices[right][cid]
            if not a['valid'] or not b['valid']:
                continue
            pair_check(a['result'], b['result'])
            ap = {p['index']: p for p in points(out, a)}
            bp = {p['index']: p for p in points(out, b)}
            need((index in ap) == (index in bp), 'paired source point reachability differs before intervention')
            if index not in ap:
                prefixes.append({'case': cid, 'left': left, 'right': right, 'checkpoint': index, 'reached': False})
                continue
            need(ap[index] == bp[index], 'sequential probe pre-state differs')
            step = ap[index]['step']
            aa = read((out/a['result_path']).parent/'actions.json')[:step]
            ba = read((out/b['result_path']).parent/'actions.json')[:step]
            need(aa == ba, 'sequential probe physical prefix differs')
            prefixes.append({'case': cid, 'left': left, 'right': right, 'checkpoint': index, 'reached': True,
                             'physical_prefix_sha256': digest(aa)})
    summaries, interactions = {}, []
    for arm, rows in matrices.items():
        summaries[arm] = {'cases': len(rows), 'valid': sum(r['valid'] for r in rows.values()),
            'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values()),
            'physical_steps': sum((r['result'] or {}).get('env_steps') or 0 for r in rows.values()),
            'state_queries': sum((r['result'] or {}).get('public_state_queries') or 0 for r in rows.values())}
    for case in m['cases']:
        cid = case['id']
        if not all(matrices[a][cid]['valid'] for a in ARMS):
            continue
        success = {a: matrices[a][cid]['result']['success'] for a in ARMS}
        for name in ('simple', 'matched', 'unfed'):
            interactions.append({'case': cid, 'late_body': name, 'outcomes': success,
                'binary_interaction': int(success['both_'+name])-int(success['early'])-int(success['late_'+name])+int(success['none']),
                'requires_both_in_this_case': success['both_'+name] and not any(success[a] for a in ('none', 'early', 'late_'+name))})
    unknown = sum(e['steps'] is None or e['queries'] is None for e in episodes.values())
    return {'schema': 'recovery-sequence-diagnostic-audit-v1', 'audit_valid': True,
            'complete_valid': not execution['invalid_executions'] and not unknown,
            'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
            'arms': summaries, 'interactions': interactions, 'intervention_events': events, 'paired_prefixes': prefixes,
            'new_native_costs': {'attempts': len(episodes), 'physical_steps': sum(e['steps'] or 0 for e in episodes.values()),
                                 'state_queries': sum(e['queries'] or 0 for e in episodes.values()),
                                 'invalid_executions': execution['invalid_executions'], 'unknown_cost_episodes': unknown, 'model_calls': 0},
            'scope': m['scope']}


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
        result = analyze(out)
        write_new(args.report, result)
        print(json.dumps({k: result[k] for k in ('complete_valid', 'arms', 'interactions', 'new_native_costs')}))
    else:
        prepare(out)


if __name__ == '__main__':
    main()
