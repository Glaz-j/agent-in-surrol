"""Fixed recovery inventory across source programs, new scenes and fault timings."""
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
from repro.recovery_grasp_repair.compiler import application as with_regrasp
from repro.recovery_grasp_tolerance.baseline import BODY, MONITOR
from repro.recovery_search import engine, execution_audit
from repro.recovery_joint_state.compact import logged
from repro.recovery_grasp_screen.analysis import compare
from scripts import run_recovery_direct_coverage as direct
from scripts import run_fresh_source_screen as screen
from scripts import run_gripper_fault_controls as controls
from scripts.run_grasp_refinement_screen import runtime_errors
from scripts.analyze_grasp_refinement_controls import recovery_witnesses
from scripts.run_recovery_fixed_pool import published

SOURCE = direct.SOURCE
COVERAGE = ROOT/'runs/recovery-direct-coverage-v1-20261116'
PROOF = ROOT/'results/recovery-direct-coverage-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-failure-distribution-v1.md'
ARMS = ('original', 'endpoint', 'regrasp', 'xy_regrasp')
SEEDS = (52000, 52001)
STARTS = (14, 22, 30)


def implementation():
    files = [Path(__file__), ROOT/'repro/recovery_grasp_repair/compiler.py',
             ROOT/'scripts/run_grasp_refinement_screen.py', ROOT/'scripts/analyze_grasp_refinement_controls.py',
             ROOT/'repro/recovery_grasp_screen/analysis.py', ROOT/'repro/recovery_joint_state/compact.py']
    return {'direct': direct.implementation(), 'controls': controls.implementation(),
            'distribution': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prerequisite():
    direct.prerequisite(); m = direct.verify(COVERAGE, reconstruct=True)
    proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or not proof['coverage_ready'] or not proof['all_source_parity']
            or not proof['all_applications_compiled'] or proof['auditor_sha256'] != sha(direct.__file__)
            or proof['manifest_sha256'] != m['sha256'] or proof['terminal_sha256'] != sha(COVERAGE/'results.json')):
        raise ValueError('all-source native attachment qualification required')
    for path, expected in proof['raw_inputs'].items():
        if sha(COVERAGE/path) != expected: raise ValueError('direct coverage evidence drift')
    inventory = verify_seal(read(screen.INVENTORY))
    expected = {'replay': direct.replay.implementation(), 'binding': controls.binding.implementation(),
        'scripts/compile_fresh_source_controls.py': sha(screen.compilation.__file__),
        'repro/recovery_binding_learning/baseline_revision.py': sha(ROOT/'repro/recovery_binding_learning/baseline_revision.py')}
    if inventory['implementation'] != expected or len(inventory['rows']) != 30:
        raise ValueError('full fixed binding inventory required')
    for path, expected in inventory['inputs'].items():
        if sha(ROOT/path) != expected: raise ValueError('binding inventory input drift')
    keys = {(r['source'], r['task'], r['arm']) for r in inventory['rows']}
    if keys != {(c['source'], c['task'], a) for c in m['cases'] for a in screen.compilation.ARMS}:
        raise ValueError('binding inventory coverage differs')
    return m, inventory


def planned(originals):
    cases = []
    for c in originals:
        for seed in SEEDS:
            prefix = f"source-{c['source']}-{c['task']}-s{seed}"
            for start in (None, *STARTS):
                condition = 'clean' if start is None else f'fault{start}'
                cases.append({**c, 'id': prefix+'-'+condition, 'seed': seed,
                    'reference_case': prefix+'-clean', 'condition_label': condition,
                    'parameters': {'enabled': start is not None, 'arm': int(c['task'] == 'BiPegTransfer'),
                                   'start': 14 if start is None else start, 'duration': 3}})
    if len(cases) != 48 or len({c['id'] for c in cases}) != 48:
        raise ValueError('complete six-source by two-scene by four-condition cohort required')
    return cases


def applications(originals, inventory, ref):
    index = {(r['source'], r['task'], r['arm']): r for r in inventory['rows']}
    apps = {}
    with registered(direct.replay.MAPPING):
        for c in originals:
            pid = c['program']; parent = read(SOURCE/'parents'/f'{pid}.json')
            apps[('original', pid)] = {'program': parent, 'kind': 'original'}
            for arm in ('endpoint', 'regrasp'):
                apps[(arm, pid)] = read(COVERAGE/'prepared'/arm/f'{pid}.json')
            row = index[(c['source'], c['task'], 'xy')]
            if row['parent_sha256'] != parent['sha256']: raise ValueError('binding source differs')
            if row['status'] == 'compiled':
                if sha(ROOT/row['path']) != row['sha256']: raise ValueError('binding application drift')
                app = with_regrasp(parent, read(ROOT/row['path']), ref, body=BODY, monitor=MONITOR)
            elif row['status'] == 'compilation_rejected':
                app = {'unsupported': True, 'compilation_record': row}
            else: raise ValueError('unrecognized compilation disposition')
            apps[('xy_regrasp', pid)] = app
    if len(apps) != 24 or sum('program' in app for app in apps.values()) != 23:
        raise ValueError('changed support requires a new plan')
    return apps


def prepare(out):
    prior, inventory = prerequisite()
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    cases = planned(prior['cases']); apps = applications(prior['cases'], inventory, ref)
    out.mkdir(parents=True, exist_ok=False)
    for (arm, pid), app in apps.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    external = [PROTOCOL, PROOF, COVERAGE/'manifest.json', COVERAGE/'results.json', screen.INVENTORY,
                *[ROOT/r['path'] for r in inventory['rows'] if r['arm'] == 'xy' and r['status'] == 'compiled']]
    write_new(out/'manifest.json', seal({'schema': 'fixed-recovery-failure-distribution-v1',
        'implementation': implementation(), 'cases': cases, 'arms': list(ARMS), 'ref': ref,
        'scene_seeds': list(SEEDS), 'fault_start_steps': list(STARTS), 'planned_slots': 192,
        'unsupported_slots': 8, 'source_count': 6, 'program_scene_pairs': 12, 'task_scene_clusters': 6,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': 184, 'model_call': 0}, 'budget_owner': 'fixed_recovery_failure_distribution_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Fixed-controller development failure inventory. Whole-controller comparisons, no local causal labels, no learned-method admission or independent-search claim.'}))
    print(json.dumps({'planned_slots': 192, 'native_attempts': 184, 'unsupported_slots': 8, 'model_calls': 0}), flush=True)


def verify(out, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['cases'] != planned(read(COVERAGE/'manifest.json')['cases'])
            or m['arms'] != list(ARMS) or m['scene_seeds'] != list(SEEDS) or m['fault_start_steps'] != list(STARTS)
            or m['planned_slots'] != 192 or m['unsupported_slots'] != 8 or m['limits'] != {'rollout': 184, 'model_call': 0}):
        raise ValueError('frozen implementation or complete schedule differs')
    for root, paths in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for path, expected in paths.items():
            if sha(root/path) != expected: raise ValueError('frozen input drift')
    if reconstruct:
        prior, inventory = prerequisite()
        for (arm, pid), app in applications(prior['cases'], inventory, m['ref']).items():
            if app != read(out/'prepared'/arm/f'{pid}.json'): raise ValueError('application reconstruction differs')
    return m


def run(out):
    m = verify(out, reconstruct=True); published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected native worker')
            return original([*command[:2], 'repro.recovery_gripper_fault.episode', *command[3:]], *args, **kwargs)
        hashes = {}
        with registered(direct.replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for arm in ARMS:
                rows = {}
                for c in m['cases']:
                    app = read(out/'prepared'/arm/f"{c['program']}.json")
                    rows[c['id']] = engine.execute_one(out, m, c, arm, app['program'], None, ledger) if 'program' in app else app
                write_new(out/'matrices'/f'{arm}.json', rows)
                hashes[arm] = sha(out/'matrices'/f'{arm}.json')
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                     'matrices': hashes, 'budget': ledger.summary()})


def headroom(tables, arms, ids):
    """No invalid/unsupported outcomes may establish fixed-library headroom."""
    if not ids: raise ValueError('nonempty predetermined case cohort required')
    invalid = [c for c in ids if not all(tables[a][c]['supported'] and tables[a][c]['valid'] for a in arms)]
    if invalid: return {'qualified': False, 'denominator': len(ids), 'unqualified_cases': invalid}
    successes = {a: [c for c in ids if tables[a][c]['success']] for a in arms}
    union = [c for c in ids if any(tables[a][c]['success'] for a in arms)]
    best = max(len(v) for v in successes.values())
    return {'qualified': True, 'denominator': len(ids), 'controller_successes': successes,
            'union_successes': union, 'best_fixed_successes': best,
            'hindsight_extra_completions': len(union)-best,
            'all_fixed_failures': [c for c in ids if c not in union],
            'scope': 'Whole-controller hindsight union, not a deployable selector or local intervention label.'}


def audit(out, destination):
    m = verify(out, reconstruct=True)
    with registered(direct.replay.MAPPING), patch.object(execution_audit, 'specification', specification), \
            patch.object(execution_audit, 'transformed_action', transformed_action):
        snapshot = execution_audit.audit(out, implementation())
    terminal = read(out/'results.json'); ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['budget'] != ledger or ledger['unsettled'] or ledger['consumed'] != m['limits']
            or set(terminal['matrices']) != set(ARMS)):
        raise ValueError('complete settled accounting required')
    records, tables, summaries, coverage = [], {}, {}, set()
    for arm in ARMS:
        path = out/'matrices'/f'{arm}.json'; rows = read(path); table = {}
        if sha(path) != terminal['matrices'][arm] or set(rows) != {c['id'] for c in m['cases']}:
            raise ValueError('matrix coverage differs')
        for c in m['cases']:
            cid = c['id']; app = read(out/'prepared'/arm/f"{c['program']}.json"); row = rows[cid]
            if 'program' not in app:
                if row != app: raise ValueError('unsupported slot differs')
                table[cid] = {'supported': False, 'valid': False, 'success': False, 'steps': None, 'queries': None}
                records.append({'arm': arm, 'case': cid, **table[cid], 'rejection': app}); continue
            directory = out/arm/cid; job = read(directory.parent/(cid+'-job.json'))
            result = read(directory/'result.json') if (directory/'result.json').exists() else None
            expected_case = {'id': arm+'/'+cid, 'seed': c['seed'],
                'condition': specification(c['parameters'], c['task'], app['program']['max_episode_steps'])['condition']}
            if (job['program'] != app['program'] or job['policy'] is not None or job['case'] != expected_case
                    or job['scenario_parameters'] != c['parameters'] or row['result'] != result
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']
                    or row['result_path'] != f'{arm}/{cid}/result.json'):
                raise ValueError('compiled application/request/receipt differs')
            checks = {'native_valid': row['valid']}; errors = runtime_errors(directory)
            repairs, witnesses, decisions, fault = [], [], None, None
            if row['valid']:
                original = read(out/'original'/cid/'result.json')
                clean = read(out/arm/c['reference_case']/'result.json')
                checks['same_initial'] = all(result[k] == original[k] == clean[k]
                    for k in ('initial_scene_sha256', 'initial_observation_sha256'))
                fault = controls.fault_evidence(directory, result, c)
                if c['parameters']['enabled']:
                    actions = read(directory/'actions.json'); reference = read(out/arm/c['reference_case']/'actions.json')
                    start = c['parameters']['start']
                    checks['prefault_parity'] = actions[:start] == reference[:start]
                    checks['first_fault_request'] = len(actions) <= start or len(reference) <= start or actions[start]['requested'] == reference[start]['requested']
                if not errors:
                    try:
                        events = logged(directory, 'MONITOR_EVENT')
                        if arm == 'original':
                            checks['no_original_recovery'] = not events
                        else:
                            repairs = [e for e in events if e['repaired']]
                            cap = 6 if arm == 'endpoint' else 14
                            checks['recovery_budget'] = len(repairs) <= 2 and all(0 <= e['repair_steps'] <= cap for e in repairs)
                            checks['monitor_order'] = [e['index'] for e in events] == list(range(len(events)))
                            witnesses = recovery_witnesses(directory, repairs)
                        if arm == 'xy_regrasp': decisions = controls.binding.decisions(directory, app)
                    except (ValueError, KeyError, TypeError) as exc:
                        errors.append({'stage': 'recovery_replay', 'error_type': type(exc).__name__})
            checks['runtime_errors_absent'] = not errors
            table[cid] = {'supported': True, 'valid': all(checks.values()),
                'success': bool(all(checks.values()) and result['success']),
                'steps': result.get('env_steps') if result else None, 'queries': result.get('public_state_queries') if result else None}
            records.append({'arm': arm, 'case': cid, **table[cid], 'checks': checks, 'runtime_errors': errors,
                            'repairs': repairs, 'physical_recovery': witnesses, 'binding_decisions': decisions, 'fault': fault})
            coverage.add(arm+'/'+cid)
        tables[arm] = table
        summaries[arm] = {'denominator': len(table), 'attempted': sum(r['supported'] for r in table.values()),
            'unsupported': sum(not r['supported'] for r in table.values()),
            'invalid_executions': sum(r['supported'] and not r['valid'] for r in table.values()),
            'successes': sum(r['success'] for r in table.values()),
            'by_condition': {label: {'denominator': 12, 'successes': sum(table[c['id']]['success'] for c in m['cases'] if c['condition_label'] == label)}
                             for label in ('clean', 'fault14', 'fault22', 'fault30')},
            'known_steps': sum(r['steps'] or 0 for r in table.values()), 'known_queries': sum(r['queries'] or 0 for r in table.values())}
    if (len(records) != 192 or len(coverage) != 184 or sum(not r['supported'] for r in records) != 8
            or coverage != {r['path'] for r in snapshot['episode_rows']} or len(list(out.rglob('*-job.json'))) != 184):
        raise ValueError('unaccounted native attempt or planned slot')
    ids = [c['id'] for c in m['cases']]
    common = [c for c in ids if all(tables[a][c]['supported'] for a in ARMS)]
    if len(common) != 40: raise ValueError('common coverage differs')
    comparisons = {}
    for a in ARMS:
        for b in ARMS:
            if a == b: continue
            matched = [c for c in ids if tables[a][c]['supported'] and tables[b][c]['supported']]
            comparisons[a+'_vs_'+b] = compare({c: tables[a][c] for c in matched}, {c: tables[b][c] for c in matched})
    opportunities = []
    for c in m['cases']:
        cid = c['id']; available = [a for a in ARMS[1:] if tables[a][cid]['supported']]
        valid = all(tables[a][cid]['valid'] for a in ('original', *available))
        opportunities.append({'case': cid, 'task': c['task'], 'source': c['source'], 'seed': c['seed'],
            'condition': c['condition_label'], 'clean_reference': c['reference_case'],
            'qualified': valid, 'all_controls_supported': len(available) == 3,
            'original_success': tables['original'][cid]['success'] if tables['original'][cid]['valid'] else None,
            'original_clean_success': tables['original'][c['reference_case']]['success'] if tables['original'][c['reference_case']]['valid'] else None,
            'successful_fixed_controls': [a for a in available if tables[a][cid]['success']],
            'all_available_fixed_failed': valid and all(not tables[a][cid]['success'] for a in available)})
    report = seal({'schema': 'fixed-recovery-failure-distribution-audit-v1',
        'complete_accounting': True, 'comparison_valid': all(r['valid'] for r in records if r['supported']),
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'records': records, 'summaries': summaries, 'comparisons': comparisons, 'opportunities': opportunities,
        'headroom_common_40': headroom(tables, ARMS[1:], common),
        'headroom_direct_48': headroom(tables, ('endpoint', 'regrasp'), ids), 'snapshot': snapshot,
        'costs': {'native_attempts': 184, 'model_calls': 0,
            'known_steps': sum(r['steps'] or 0 for r in records), 'known_queries': sum(r['queries'] or 0 for r in records),
            'unknown_cost_attempts': sum(r['supported'] and (r['steps'] is None or r['queries'] is None) for r in records)},
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('comparison_valid', 'summaries', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())

if __name__ == '__main__': main()
