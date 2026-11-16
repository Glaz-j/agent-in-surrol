"""All-source direct recovery compilation and disabled-monitor native parity."""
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
from repro.recovery_direct_attachment.compiler import ARMS, application
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import engine, execution_audit
from repro.recovery_joint_state.compact import logged
from scripts import run_fresh_source_replay as replay
from scripts.run_grasp_refinement_screen import runtime_errors
from scripts.run_recovery_refresh_probe_preflight import semantic_trace
from scripts.run_recovery_fixed_pool import published

SOURCE = ROOT/'runs/recovery-fresh-source-replay-v1-20261116'
PROOF = ROOT/'results/recovery-fresh-source-replay-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-direct-attachment-preflight-v1.md'


def implementation():
    files = [Path(__file__), ROOT/'repro/monitor_learning/compiler.py',
             ROOT/'repro/recovery_discovery/ablation.py', ROOT/'repro/recovery_grasp_repair/baseline.py',
             ROOT/'repro/recovery_grasp_repair_v2/baseline.py', ROOT/'repro/recovery_grasp_tolerance/baseline.py',
             ROOT/'scripts/run_grasp_refinement_screen.py', ROOT/'scripts/run_recovery_refresh_probe_preflight.py',
             ROOT/'repro/recovery_joint_state/compact.py',
             *sorted((ROOT/'repro/recovery_direct_attachment').glob('*.py'))]
    return {'native': replay.implementation(), 'attachment': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prerequisite():
    m = replay.verify(SOURCE); proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or not proof['replay_qualification_passed']
            or proof['manifest_sha256'] != m['sha256'] or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(replay.__file__) or len(m['cases']) != 6):
        raise ValueError('all six qualified original programs required')
    for path, expected in proof['raw_inputs'].items():
        if sha(SOURCE/path) != expected: raise ValueError('original replay evidence drift')
    return m


def compile_all(cases, ref):
    apps, inventory = {}, []
    with registered(replay.MAPPING):
        for c in cases:
            parent = read(SOURCE/'parents'/f"{c['program']}.json")
            for arm in ARMS:
                try:
                    app = application(parent, arm, ref)
                except Exception as exc:
                    app = {'unsupported': True, 'error_type': type(exc).__name__, 'reason': str(exc)}
                apps[(arm, c['program'])] = app
                inventory.append({'arm': arm, 'program': c['program'], 'source': c['source'], 'task': c['task'],
                    'parent_sha256': parent['sha256'], 'supported': 'program' in app,
                    'source_preservation': app.get('direct_attachment'), 'rejection': app if 'program' not in app else None})
    return apps, inventory


def prepare(out):
    prior = prerequisite(); ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps, inventory = compile_all(prior['cases'], ref)
    out.mkdir(parents=True, exist_ok=False)
    for (arm, pid), app in apps.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    write_new(out/'compilation.json', inventory)
    attempts = sum('program' in apps[('instrumented', c['program'])] for c in prior['cases'])
    external = [PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json']
    write_new(out/'manifest.json', seal({'schema': 'direct-native-recovery-coverage-v1',
        'implementation': implementation(), 'ref': ref, 'cases': prior['cases'],
        'compiled_arms': list(ARMS), 'executed_arms': ['instrumented'], 'source_denominator': 6,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': attempts, 'model_call': 0}, 'budget_owner': 'direct_native_recovery_coverage_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'All six original programs, direct body-only attachment compilation and disabled-monitor replay. No binding compiler, source-variable updates or enabled-recovery efficacy claims.'}))
    print(json.dumps({'compiled': sum(r['supported'] for r in inventory), 'compilation_slots': 18,
                      'native_attempts': attempts, 'model_calls': 0}), flush=True)


def verify(out, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['cases'] != read(SOURCE/'manifest.json')['cases']
            or m['compiled_arms'] != list(ARMS) or m['executed_arms'] != ['instrumented'] or m['source_denominator'] != 6):
        raise ValueError('frozen all-source schedule drift')
    for root, table in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for path, expected in table.items():
            if sha(root/path) != expected: raise ValueError('frozen input drift')
    inventory = read(out/'compilation.json')
    if len(inventory) != 18 or m['limits'] != {'rollout': sum(r['supported'] for r in inventory if r['arm'] == 'instrumented'), 'model_call': 0}:
        raise ValueError('complete compilation inventory/budget required')
    if reconstruct:
        apps, expected = compile_all(m['cases'], m['ref'])
        if inventory != expected: raise ValueError('compilation inventory reconstruction differs')
        for (arm, pid), app in apps.items():
            if app != read(out/'prepared'/arm/f'{pid}.json'): raise ValueError('application reconstruction differs')
    return m


def run(out):
    prerequisite(); m = verify(out, reconstruct=True); published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_native_sources.episode', *command[3:]], *args, **kwargs)
        rows = {}
        with registered(replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for c in m['cases']:
                app = read(out/'prepared/instrumented'/f"{c['program']}.json")
                rows[c['id']] = engine.execute_one(out, m, c, 'instrumented', app['program'], None, ledger) if 'program' in app else app
        write_new(out/'matrix.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                     'matrix_sha256': sha(out/'matrix.json'), 'budget': ledger.summary()})


def audit(out, destination):
    prerequisite(); m = verify(out, reconstruct=True)
    with registered(replay.MAPPING), patch.object(execution_audit, 'specification', specification):
        snapshot = execution_audit.audit(out, implementation())
    rows = read(out/'matrix.json'); terminal = read(out/'results.json')
    ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256'] or terminal['budget'] != ledger
            or ledger['unsettled'] or ledger['consumed'] != m['limits'] or terminal['matrix_sha256'] != sha(out/'matrix.json')
            or set(rows) != {c['id'] for c in m['cases']}): raise ValueError('complete settled matrix required')
    records, coverage = [], set()
    for c in m['cases']:
        cid = c['id']; app = read(out/'prepared/instrumented'/f"{c['program']}.json"); row = rows[cid]
        if 'program' not in app:
            if row != app: raise ValueError('unsupported source changed')
            records.append({'case': cid, 'supported': False, 'qualified': False, 'rejection': app}); continue
        directory = out/'instrumented'/cid; reference = SOURCE/'original'/cid
        job = read(directory.parent/(cid+'-job.json'))
        result = read(directory/'result.json') if (directory/'result.json').exists() else None
        if (job['program'] != app['program'] or job['policy'] is not None or job['case']['seed'] != c['seed']
                or job['scenario_parameters'] != c['parameters'] or row['result'] != result
                or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']
                or row['result_path'] != f'instrumented/{cid}/result.json'):
            raise ValueError('planned native replay differs')
        checks = {'native_valid': row['valid']}; errors = runtime_errors(directory); events = None
        if row['valid']:
            old = read(reference/'result.json')
            checks['outcome_cost_initial_parity'] = all(result[k] == old[k] for k in (
                'success', 'env_steps', 'public_state_queries', 'initial_scene_sha256', 'initial_observation_sha256'))
            checks['full_action_final_state_parity'] = all(read(directory/p) == read(reference/p) for p in ('actions.json', 'final_state.json'))
            checks['full_public_trace_parity'] = semantic_trace(directory) == semantic_trace(reference)
            if not errors:
                try:
                    events = logged(directory, 'MONITOR_EVENT')
                    count = sum(c['name'] == 'move_to' for c in read(directory/'public_trace.json'))
                    checks['complete_disabled_monitor_events'] = len(events) == count and [e['index'] for e in events] == list(range(count))
                    checks['no_monitor_interventions'] = all(not e['check'] and not e['fired'] and not e['repaired'] and e['repair_steps'] == 0 for e in events)
                except (ValueError, TypeError, KeyError) as exc:
                    errors.append({'stage': 'disabled_monitor_replay', 'error_type': type(exc).__name__})
        checks['runtime_errors_absent'] = not errors
        records.append({'case': cid, 'supported': True, 'qualified': all(checks.values()), 'checks': checks,
            'runtime_errors': errors, 'monitor_events': events, 'success': result.get('success') if result else None,
            'steps': result.get('env_steps') if result else None, 'queries': result.get('public_state_queries') if result else None})
        coverage.add('instrumented/'+cid)
    if (len(records) != 6 or len(coverage) != m['limits']['rollout']
            or coverage != {r['path'] for r in snapshot['episode_rows']} or len(list(out.rglob('*-job.json'))) != len(coverage)):
        raise ValueError('unaccounted source or attempt')
    inventory = read(out/'compilation.json'); all_compiled = all(r['supported'] for r in inventory)
    report = seal({'schema': 'direct-native-recovery-coverage-audit-v1', 'complete_accounting': True,
        'all_source_parity': all(r['qualified'] for r in records), 'all_applications_compiled': all_compiled,
        'coverage_ready': all_compiled and all(r['qualified'] for r in records),
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'compilation': inventory, 'records': records, 'snapshot': snapshot,
        'costs': {'native_attempts': len(coverage), 'model_calls': 0,
            'known_steps': sum(r.get('steps') or 0 for r in records), 'known_queries': sum(r.get('queries') or 0 for r in records),
            'unknown_cost_attempts': sum(r['supported'] and (r.get('steps') is None or r.get('queries') is None) for r in records)},
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('coverage_ready', 'all_applications_compiled', 'all_source_parity', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())

if __name__ == '__main__': main()
