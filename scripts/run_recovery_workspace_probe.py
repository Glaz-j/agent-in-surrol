"""Two predeclared, observational replays of the existing dual-arm failure."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_native_sources.registry import registered
from repro.recovery_gripper_fault.scenarios import specification, transformed_action
from repro.recovery_workspace_probe.observer import command_geometry, verify_command
from repro.recovery_search import engine, execution_audit
from scripts import analyze_suffix_control_context as source
from scripts import run_recovery_suffix_pair_parity as parity
from scripts.run_recovery_refresh_probe_preflight import semantic_trace
from scripts.run_grasp_refinement_screen import runtime_errors
from scripts.run_recovery_fixed_pool import published
from scripts.analyze_grasp_refinement_controls import recovery_witnesses
from repro.recovery_joint_state.compact import logged

PROTOCOL = ROOT/'docs/recovery-workspace-probe-v1.md'
LABEL = 'observed'
DIAGNOSTIC = 'host_diagnostics/workspace-clips.json'


def implementation():
    with source.driver.context(): native = source.driver.implementation()
    files = [Path(__file__), Path(source.__file__), Path(__file__).with_name('analyze_grasp_refinement_controls.py'),
             *sorted((ROOT/'repro/recovery_workspace_probe').glob('*.py'))]
    return {'native_controls': native, 'probe': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prerequisite():
    source.analyze()
    proof = verify_seal(read(source.PROOF)); m = verify_seal(read(source.RUN/'manifest.json'))
    if not proof['comparison_valid']: raise ValueError('complete valid source required')
    cases = [c for c in m['cases'] if c['task'] == 'BiPegTransfer' and c['variant'] == 'snapshot' and c['source'] == 100]
    if len(cases) != 2 or [c['parameters']['enabled'] for c in cases] != [False, True]:
        raise ValueError('exact clean/fault pair required')
    if len({c['program'] for c in cases}) != 1: raise ValueError('one exact source required')
    app_path = source.RUN/'prepared/xy_regrasp'/f"{cases[0]['program']}.json"
    return cases, app_path


def prepare(out):
    cases, app_path = prerequisite()
    out.mkdir(parents=True, exist_ok=False)
    # Copy bytes; no recompile, regeneration or normalization of the program.
    (out/'application.json').write_bytes(app_path.read_bytes())
    external = [PROTOCOL, source.PROOF, source.RUN/'manifest.json', source.RUN/'results.json', app_path]
    write_new(out/'manifest.json', seal({'schema': 'native-workspace-observation-v1', 'implementation': implementation(),
        'cases': cases, 'arms': [LABEL], 'planned_slots': 2,
        'inputs': {'application.json': sha(out/'application.json')},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': 2, 'model_call': 0}, 'budget_owner': 'native_workspace_observation_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Post-outcome selected diagnostic replays, exact historical programs and scenes. Host-only EEF command observations; no correction, learned method, independent replication or held-out efficacy claim.'}))
    print(json.dumps({'slots': 2, 'model_calls': 0, 'program_sha256': read(app_path)['program']['sha256']}), flush=True)


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    cases, app_path = prerequisite()
    if (m['implementation'] != implementation() or m['cases'] != cases or m['arms'] != [LABEL]
            or m['planned_slots'] != 2 or m['limits'] != {'rollout': 2, 'model_call': 0}
            or (out/'application.json').read_bytes() != app_path.read_bytes()):
        raise ValueError('frozen diagnostic plan drift')
    for root, table in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for path, expected in table.items():
            if sha(root/path) != expected: raise ValueError('frozen input drift')
    return m


def run(out):
    m = verify(out); published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_workspace_probe.episode', *command[3:]], *args, **kwargs)
        rows = {}
        with registered(parity.replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for c in m['cases']:
                rows[c['id']] = engine.execute_one(out, m, c, LABEL, read(out/'application.json')['program'], None, ledger)
        write_new(out/'matrix.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'matrix_sha256': sha(out/'matrix.json'), 'budget': ledger.summary()})


def geometry_evidence(directory):
    actions, observations = read(directory/'actions.json'), read(directory/DIAGNOSTIC)
    if len(actions) != len(observations): raise ValueError('one observer record per native step required')
    for index, (action, observation) in enumerate(zip(actions, observations)):
        if (observation['step'] != index or observation['applied_action'] != action['applied']
                or [a['arm'] for a in observation['arms']] != [0, 1]):
            raise ValueError('observer/action mapping differs')
        for arm, a in enumerate(observation['arms']):
            expected = command_geometry(a['eef_before_world'], action['applied'][arm*5:arm*5+3], a['workspace_limits_world'], a['scale'])
            if any(a[key] != value for key, value in expected.items()): raise ValueError('clipping formula differs')
            if (a['tip_before_world'] != action['tip_before'][arm]
                    or np.asarray(a['eef_pose_before_world'])[:3, 3].tolist() != a['eef_before_world']):
                raise ValueError('tip/EEF observation mapping differs')
            verify_command(a, a['accepted_command_world'])
    repairs = [e for e in logged(directory, 'MONITOR_EVENT') if e['repaired']]
    witnesses = recovery_witnesses(directory, repairs)
    calls = []; recovery_indices = {i for w in witnesses for i in w['physical_call_indices']}
    for index, c in enumerate(read(directory/'public_trace.json')):
        if c['name'] == 'view_env_state': continue
        start, stop = c['before'][0]['step'], c['after'][0]['step']
        members = range(2) if c['name'] == 'move_to_both' else [c['arguments']['arm']]
        for arm in members:
            selected = [o['arms'][arm] for o in observations[start:stop]]
            clipping = [{'step': start+i, 'delta_mm': [1000*x for x in a['clipping_delta_m']],
                'unclipped_world': a['unclipped_command_world'], 'accepted_world': np.asarray(a['accepted_command_world'])[:3, 3].tolist(),
                'tip_minus_eef_before_m': ((np.asarray(a['tip_before_world'])-a['eef_before_world'])/a['scale']).tolist()}
                for i, a in enumerate(selected) if max(map(abs, a['clipping_delta_m'])) > 1e-10]
            calls.append({'trace_index': index, 'primitive': c['name'], 'arm': arm, 'start_step': start, 'end_step': stop,
                'during_recovery': index in recovery_indices, 'arguments': c['arguments'],
                'move_result': c['returned'].get('log', {}).get('result'),
                'clipped_steps': clipping, 'holding_before': c['before'][arm]['holding'], 'holding_after': c['after'][arm]['holding']})
    return {'observed_steps': len(observations), 'observed_arm_commands': 2*len(observations),
        'clipped_arm_commands': sum(max(map(abs, a['clipping_delta_m'])) > 1e-10 for o in observations for a in o['arms']),
        'recoveries': witnesses, 'physical_calls': calls}


def audit(out, destination):
    m = verify(out)
    with registered(parity.replay.MAPPING), patch.object(execution_audit, 'specification', specification), patch.object(execution_audit, 'transformed_action', transformed_action):
        snapshot = execution_audit.audit(out, implementation())
    terminal = read(out/'results.json'); rows = read(out/'matrix.json')
    ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['matrix_sha256'] != sha(out/'matrix.json') or terminal['budget'] != ledger
            or ledger['unsettled'] or ledger['consumed'] != m['limits'] or set(rows) != {c['id'] for c in m['cases']}):
        raise ValueError('complete settled two-attempt ledger/matrix required')
    records = []
    for c in m['cases']:
        directory = out/LABEL/c['id']; reference = source.RUN/'xy_regrasp'/c['id']
        row = rows[c['id']]; job = read(directory.parent/(c['id']+'-job.json'))
        r = read(directory/'result.json') if (directory/'result.json').exists() else None
        if (job['program'] != read(out/'application.json')['program'] or job['policy'] is not None
                or job['case']['seed'] != c['seed'] or job['scenario_parameters'] != c['parameters']
                or row['result'] != r or row['receipt'] != read(directory/'receipt.json')
                or row['valid'] != row['receipt']['valid'] or row['result_path'] != f"{LABEL}/{c['id']}/result.json"):
            raise ValueError('observed execution differs from frozen program/case')
        checks = {'native_valid': row['valid']}; errors = runtime_errors(directory); geometry = None
        if row['valid']:
            historical = read(reference/'result.json')
            checks['outcome_cost_initial_parity'] = all(r[k] == historical[k] for k in (
                'success', 'env_steps', 'public_state_queries', 'initial_scene_sha256', 'initial_observation_sha256'))
            checks['action_final_state_parity'] = all(read(directory/p) == read(reference/p) for p in ('actions.json', 'final_state.json'))
            checks['full_public_trace_parity'] = semantic_trace(directory) == semantic_trace(reference)
            checks['diagnostic_bound_in_result'] = DIAGNOSTIC in r['evidence_sha256']
            try:
                geometry = geometry_evidence(directory); checks['complete_observer_parity'] = True
            except (ValueError, KeyError, TypeError, FileNotFoundError) as exc:
                checks['complete_observer_parity'] = False
                errors.append({'stage': 'workspace_observer', 'error_type': type(exc).__name__, 'reason': str(exc)})
        checks['runtime_errors_absent'] = not errors
        records.append({'case': c['id'], 'qualified': all(checks.values()), 'checks': checks,
            'runtime_errors': errors, 'success': r.get('success') if r else None,
            'steps': r.get('env_steps') if r else None, 'queries': r.get('public_state_queries') if r else None,
            'geometry': geometry})
    if ({r['path'] for r in snapshot['episode_rows']} != {f"{LABEL}/{c['id']}" for c in m['cases']}
            or len(list(out.rglob('*-job.json'))) != 2): raise ValueError('unaccounted native attempts')
    report = seal({'schema': 'native-workspace-observation-audit-v1', 'complete_accounting': True,
        'comparison_valid': all(r['qualified'] for r in records), 'manifest_sha256': m['sha256'],
        'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__), 'records': records,
        'snapshot': snapshot, 'costs': {'native_attempts': 2, 'model_calls': 0,
            'known_steps': sum(r['steps'] or 0 for r in records), 'known_queries': sum(r['queries'] or 0 for r in records),
            'unknown_cost_attempts': sum(r['steps'] is None or r['queries'] is None for r in records)},
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('comparison_valid', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())

if __name__ == '__main__': main()
