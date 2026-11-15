"""Compare unchanged simple and fixed-xy recovery on the qualified fault cohort."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_native_sources.registry import registered
from repro.recovery_gripper_fault.scenarios import specification, transformed_action
from repro.recovery_search import engine, execution_audit
from scripts import run_fresh_source_replay as replay
from scripts import run_fresh_source_screen as screen
from scripts import run_gripper_fault_smoke as smoke
from scripts import run_binding_policy_preflight as binding

SOURCE = ROOT/'runs/recovery-gripper-fault-smoke-v1-20261116'
PROOF = ROOT/'results/recovery-gripper-fault-smoke-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-gripper-fault-controls-v1.md'
ARMS = ('none', 'xy')


def implementation():
    return {'screen': screen.implementation(), 'fault_smoke': smoke.implementation(), 'controls': sha(__file__)}


def prerequisite():
    prior = smoke.verify(SOURCE); proof = verify_seal(read(PROOF))
    if not (proof['interface_qualified'] and proof['complete_accounting']
            and proof['manifest_sha256'] == prior['sha256']
            and proof['auditor_sha256'] == sha(smoke.__file__)
            and proof['terminal_sha256'] == sha(SOURCE/'results.json')):
        raise ValueError('qualified original-program gripper interface required')
    for p, h in proof['raw_inputs'].items():
        if sha(SOURCE/p) != h: raise ValueError('qualification evidence drift')
    return prior


def prepare(out):
    prior = prerequisite(); inventory = verify_seal(read(screen.INVENTORY))
    expected = {'replay': replay.implementation(), 'binding': binding.implementation(),
        'scripts/compile_fresh_source_controls.py': sha(screen.compilation.__file__),
        'repro/recovery_binding_learning/baseline_revision.py': sha(ROOT/'repro/recovery_binding_learning/baseline_revision.py')}
    if inventory['implementation'] != expected: raise ValueError('compiled inventory implementation drift')
    for p, h in inventory['inputs'].items():
        if sha(ROOT/p) != h: raise ValueError('compiled inventory input drift')
    index = {(r['source'], r['task'], r['arm']): r for r in inventory['rows']}
    apps = {}
    for c in prior['cases']:
        for arm in ARMS:
            row = index[(c['source'], c['task'], arm)]
            if row['status'] != 'compiled' or sha(ROOT/row['path']) != row['sha256']:
                raise ValueError('all six unchanged compiled controls required')
            if row['parent_sha256'] != read(SOURCE/'parents'/f"{c['program']}.json")['sha256']:
                raise ValueError('compiled original source differs')
            apps[(arm, c['program'])] = read(ROOT/row['path'])
    out.mkdir(parents=True, exist_ok=False)
    for (arm, pid), app in apps.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    external = [PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json', screen.INVENTORY]
    write_new(out/'manifest.json', seal({'schema': 'gripper-command-fault-controls-v1',
        'implementation': implementation(), 'cases': prior['cases'], 'arms': list(ARMS),
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': 12, 'model_call': 0}, 'budget_owner': 'gripper_fault_controls_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Unchanged simple physical recovery and fixed xy controls; no learned algorithm claim.'}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['limits'] != {'rollout': 12, 'model_call': 0}
            or m['arms'] != list(ARMS) or m['cases'] != smoke.verify(SOURCE)['cases']):
        raise ValueError('implementation, schedule or budget drift')
    for root, paths in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p, h in paths.items():
            if sha(root/p) != h: raise ValueError('frozen input drift')
    return m


def run(out):
    m = verify(out)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_gripper_fault.episode', *command[3:]], *args, **kwargs)
        hashes = {}
        with registered(replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for arm in ARMS:
                rows = {c['id']: engine.execute_one(out, m, c, arm,
                    read(out/'prepared'/arm/f"{c['program']}.json")['program'], None, ledger) for c in m['cases']}
                write_new(out/'matrices'/f'{arm}.json', rows)
                hashes[arm] = sha(out/'matrices'/f'{arm}.json')
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                     'matrices': hashes, 'budget': ledger.summary()})


def fault_evidence(directory, result, case):
    actions = read(directory/'actions.json'); events = read(directory/'gripper-fault-events.json')
    status = read(directory/'gripper-fault-status.json')
    fault = specification(case['parameters'], case['task'], result['max_episode_steps'])['jaw_override']
    index = 5*fault['arm']+4
    if (read(directory/'gripper-fault-plan.json') != fault or status['scheduled'] != fault
            or [e['step'] for e in events] != [a['step'] for a in actions
                if fault['enabled'] and fault['start_step'] <= a['step'] < fault['stop_step_exclusive']]
            or status['observed_window_steps'] != len(events)
            or status['changed_command_steps'] != sum(e['command_changed'] for e in events)
            or status['holding_loss_steps'] != [e['step'] for e in events
                if e['before'][fault['arm']]['holding'] and not e['after'][fault['arm']]['holding']]):
        raise ValueError('fault event coverage/status mismatch')
    for e in events:
        a = actions[e['step']]
        if not (e['arm'] == fault['arm'] and e['goal_unchanged'] and e['goal_before'] == e['goal_after']
                and e['requested_jaw'] == a['requested'][index] and e['applied_jaw'] == a['applied'][index]
                and e['command_changed'] == (e['requested_jaw'] != e['applied_jaw'])):
            raise ValueError('fault event differs from measured command or goal')
    return status


def audit(out, dest):
    m = verify(out); prerequisite()
    with registered(replay.MAPPING), patch.object(execution_audit, 'specification', specification), \
            patch.object(execution_audit, 'transformed_action', transformed_action):
        snapshot = execution_audit.audit(out, implementation())
    terminal = read(out/'results.json')
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['budget'] != budget or budget['unsettled'] or budget['consumed'] != m['limits']):
        raise ValueError('complete terminal accounting required')
    records, summaries, covered = [], {}, set()
    for arm in ARMS:
        path = out/'matrices'/f'{arm}.json'; rows = read(path)
        if sha(path) != terminal['matrices'][arm] or set(rows) != {c['id'] for c in m['cases']}:
            raise ValueError('complete matrix required')
        for c in m['cases']:
            cid = c['id']; directory = out/arm/cid; row = rows[cid]
            app = read(out/'prepared'/arm/f"{c['program']}.json")
            job = read(directory.parent/(cid+'-job.json'))
            result = read(directory/'result.json') if (directory/'result.json').exists() else None
            if (job['program'] != app['program'] or job['policy'] is not None or job['case']['seed'] != c['seed']
                    or job['scenario_parameters'] != c['parameters'] or row['result'] != result
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']
                    or row['result_path'] != f'{arm}/{cid}/result.json'):
                raise ValueError('planned application/request differs')
            original = read(SOURCE/'original'/cid/'result.json')
            checks = {'native_valid': row['valid']}; decisions = observed = None
            if row['valid']:
                decisions = binding.decisions(directory, app)
                observed = fault_evidence(directory, result, c)
                checks['same_initial'] = all(result[k] == original[k]
                    for k in ('initial_scene_sha256', 'initial_observation_sha256'))
                if c['parameters']['enabled']:
                    actions = read(directory/'actions.json')
                    clean = read(out/arm/(c['reference_case']+'-clean')/'actions.json')
                    start = c['parameters']['start']
                    checks['pre_fault_parity'] = actions[:start] == clean[:start]
                    checks['first_fault_request'] = (len(actions) <= start or len(clean) <= start
                        or actions[start]['requested'] == clean[start]['requested'])
            records.append({'arm': arm, 'case': cid, 'checks': checks, 'qualified': all(checks.values()),
                'success': bool(row['valid'] and result['success']), 'original_success': original['success'],
                'steps': result.get('env_steps') if result else None,
                'queries': result.get('public_state_queries') if result else None,
                'decisions': decisions, 'observed_fault': observed})
            covered.add(arm+'/'+cid)
        group = [r for r in records if r['arm'] == arm]
        summaries[arm] = {'attempted': len(group), 'successes': sum(r['success'] for r in group),
            'clean_successes': sum(r['success'] for r in group if r['case'].endswith('-clean')),
            'fault_successes': sum(r['success'] for r in group if r['case'].endswith('-fault')),
            'clean_regressions': [r['case'] for r in group if r['case'].endswith('-clean') and not r['success']],
            'steps': sum(r['steps'] or 0 for r in group), 'queries': sum(r['queries'] or 0 for r in group)}
    if len(covered) != 12 or covered != {r['path'] for r in snapshot['episode_rows']} or len(list(out.rglob('*-job.json'))) != 12:
        raise ValueError('unaccounted native attempts')
    report = seal({'schema': 'gripper-command-fault-controls-audit-v1',
        'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
        'terminal_sha256': sha(out/'results.json'), 'complete_accounting': True,
        'comparison_valid': all(r['qualified'] for r in records), 'records': records,
        'summaries': summaries, 'snapshot': snapshot,
        'costs': {'native_attempts': 12, 'model_calls': 0,
            'known_steps': sum(r['steps'] or 0 for r in records), 'known_queries': sum(r['queries'] or 0 for r in records),
            'unknown_step_attempts': sum(r['steps'] is None for r in records),
            'unknown_query_attempts': sum(r['queries'] is None for r in records)},
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(dest, report)
    print(json.dumps({k: report[k] for k in ('comparison_valid', 'summaries', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    args = p.parse_args(); out = args.out.resolve()
    if args.prepare: prepare(out)
    elif args.run: run(out)
    else: audit(out, args.audit)


if __name__ == '__main__': main()
