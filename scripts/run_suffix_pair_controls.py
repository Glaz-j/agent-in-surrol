"""Fixed-controller headroom on all audited source pairs, clean and disturbed."""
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
from repro.recovery_binding_learning.compiler import application as binding_application
from repro.recovery_binding_learning.baseline_revision import PARTIAL
from repro.recovery_grasp_repair.compiler import application as grasp_application
from repro.recovery_grasp_tolerance.baseline import BODY, MONITOR
from repro.recovery_gripper_fault.scenarios import specification, transformed_action
from repro.recovery_joint_state.compact import logged
from repro.recovery_search import engine, execution_audit
from repro.recovery_grasp_screen.analysis import compare
from scripts import run_recovery_suffix_pair_parity as parity
from scripts import run_binding_policy_preflight as binding
from scripts.run_gripper_fault_controls import fault_evidence
from scripts.run_grasp_refinement_screen import runtime_errors
from scripts.run_recovery_refresh_probe_preflight import semantic_trace
from scripts.run_recovery_fixed_pool import published

SOURCE = ROOT/'runs/recovery-suffix-pair-parity-v1-20261116'
PROOF = ROOT/'results/recovery-suffix-pair-parity-v1-20261116/final-audit.json'
BASE = ROOT/'runs/recovery-binding-policy-preflight-v2-20261116/base.json'
PROTOCOL = ROOT/'docs/recovery-suffix-pair-controls-v1.md'
ARMS = ('original', 'xy_endpoint', 'position_endpoint', 'xy_regrasp')
XY = PARTIAL.replace("ops[index] = 'refresh'", "ops[index] = 'refresh_xy'")


def implementation():
    files = [Path(__file__).resolve(), ROOT/'repro/recovery_binding_learning/baseline_revision.py',
             ROOT/'repro/recovery_grasp_repair/compiler.py', ROOT/'repro/recovery_grasp_repair/baseline.py',
             ROOT/'repro/recovery_grasp_repair_v2/baseline.py', ROOT/'repro/recovery_grasp_tolerance/baseline.py',
             ROOT/'scripts/run_gripper_fault_controls.py', ROOT/'scripts/run_grasp_refinement_screen.py',
             ROOT/'repro/recovery_grasp_screen/analysis.py', ROOT/'repro/recovery_joint_state/compact.py',
             *sorted((ROOT/'repro/recovery_gripper_fault').glob('*.py'))]
    return {'source_pairs': parity.implementation(), 'binding': binding.implementation(),
            'controls': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prerequisite():
    m = parity.verify(SOURCE); proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or not proof['all_native_parity']
            or proof['manifest_sha256'] != m['sha256'] or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(parity.__file__) or len(m['cases']) != 4):
        raise ValueError('complete four-pair native parity required')
    for path, expected in proof['raw_inputs'].items():
        if sha(SOURCE/path) != expected:
            raise ValueError('native parity raw drift')
    return m


def plans():
    prior = prerequisite(); parents, cases = {}, []
    for pair in prior['cases']:
        for variant in parity.ARMS:
            pid = len(parents)
            parents[pid] = read(SOURCE/'prepared'/variant/(pair['id']+'.json'))['program']
            for enabled in (False, True):
                prefix = pair['id']+'-'+variant
                cases.append({**pair, 'program': pid, 'source_program': pair['program'], 'variant': variant,
                    'pair': pair['id'], 'reference_case': prefix,
                    'id': prefix+('-fault' if enabled else '-clean'),
                    'parameters': {'enabled': enabled, 'arm': int(pair['task'] == 'BiPegTransfer'),
                                   'start': 22, 'duration': 3}})
    return parents, cases


def compile_controls(parents):
    base = read(BASE); ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = {}
    with registered(parity.replay.MAPPING):
        for pid, parent in parents.items():
            for arm in ARMS:
                try:
                    if arm == 'original': app = {'program': parent}
                    else:
                        app = binding_application(parent, base, ref, PARTIAL if arm == 'position_endpoint' else XY)
                        if arm == 'xy_regrasp':
                            app = grasp_application(parent, app, ref, body=BODY, monitor=MONITOR)
                except Exception as exc:
                    app = {'unsupported': True, 'error_type': type(exc).__name__, 'reason': str(exc)}
                apps[(arm, pid)] = app
    return apps


def prepare(out):
    parents, cases = plans(); apps = compile_controls(parents)
    out.mkdir(parents=True, exist_ok=False)
    for pid, parent in parents.items(): write_new(out/'parents'/f'{pid}.json', parent)
    for (arm, pid), app in apps.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    external = [BASE, PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json']
    attempts = sum('program' in apps[(a, c['program'])] for a in ARMS for c in cases)
    write_new(out/'manifest.json', seal({'schema': 'suffix-pair-fixed-controls-v1', 'implementation': implementation(),
        'cases': cases, 'arms': list(ARMS), 'source_denominator': 6, 'paired_sources': 4, 'planned_slots': 64,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': attempts, 'model_call': 0}, 'budget_owner': 'suffix_pair_fixed_controls_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Complete fixed-controller development screen, four source pairs and two conditions. Shared fault schedule is not a recovery-time allocation. No learned policy or optimal-repair label is produced.'}))
    print(json.dumps({'planned_slots': 64, 'native_attempts': attempts,
                      'unsupported_applications': [list(k) for k, v in apps.items() if 'program' not in v]}), flush=True)


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['arms'] != list(ARMS) or m['planned_slots'] != 64:
        raise ValueError('implementation or complete schedule drift')
    for root, table in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for path, expected in table.items():
            if sha(root/path) != expected: raise ValueError('frozen input drift')
    parents, cases = plans()
    if cases != m['cases'] or len(cases) != 16: raise ValueError('source-pair coverage differs')
    apps = compile_controls(parents)
    for pid, parent in parents.items():
        if read(out/'parents'/f'{pid}.json') != parent: raise ValueError('parent differs')
    for (arm, pid), app in apps.items():
        if read(out/'prepared'/arm/f'{pid}.json') != app: raise ValueError('application reconstruction differs')
    if m['limits'] != {'rollout': sum('program' in apps[(a, c['program'])] for a in ARMS for c in cases), 'model_call': 0}:
        raise ValueError('physical budget differs from complete compilation inventory')
    return m


def run(out):
    m = verify(out); published(out, 'manifest.json'); published(PROOF.parent, PROOF.name)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_gripper_fault.episode', *command[3:]], *args, **kwargs)
        hashes = {}
        with registered(parity.replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for arm in ARMS:
                rows = {}
                for case in m['cases']:
                    app = read(out/'prepared'/arm/f"{case['program']}.json")
                    rows[case['id']] = (engine.execute_one(out, m, case, arm, app['program'], None, ledger)
                                        if 'program' in app else app)
                write_new(out/'matrices'/f'{arm}.json', rows); hashes[arm] = sha(out/'matrices'/f'{arm}.json')
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                     'matrices': hashes, 'budget': ledger.summary()})


def audit(out, destination):
    m = verify(out)
    with registered(parity.replay.MAPPING), patch.object(execution_audit, 'specification', specification), \
            patch.object(execution_audit, 'transformed_action', transformed_action):
        snapshot = execution_audit.audit(out, implementation())
    terminal = read(out/'results.json'); ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['budget'] != ledger or ledger['unsettled'] or ledger['consumed'] != m['limits']):
        raise ValueError('complete settled terminal budget required')
    records, tables, summaries, coverage = [], {}, {}, set()
    for arm in ARMS:
        path = out/'matrices'/f'{arm}.json'; rows = read(path); table = {}
        if sha(path) != terminal['matrices'][arm] or set(rows) != {c['id'] for c in m['cases']}:
            raise ValueError('complete matrix differs')
        for c in m['cases']:
            cid = c['id']; app = read(out/'prepared'/arm/f"{c['program']}.json"); row = rows[cid]
            if 'program' not in app:
                if row != app: raise ValueError('unsupported application changed')
                table[cid] = {'valid': False, 'success': False, 'steps': None, 'queries': None}
                records.append({'arm': arm, 'case': cid, 'supported': False, 'reason': app})
                continue
            directory = out/arm/cid; job = read(directory.parent/(cid+'-job.json'))
            result = read(directory/'result.json') if (directory/'result.json').exists() else None
            if (job['program'] != app['program'] or job['policy'] is not None or job['case']['seed'] != c['seed']
                    or job['scenario_parameters'] != c['parameters'] or row['result'] != result
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']
                    or row['result_path'] != f'{arm}/{cid}/result.json'):
                raise ValueError('native attempt differs from planned application')
            checks = {'native_valid': row['valid']}; errors = runtime_errors(directory)
            decisions = observed = None; repairs = []
            reference = SOURCE/c['variant']/c['pair']
            if row['valid']:
                historical = read(reference/'result.json')
                checks['same_initial_state'] = all(result[k] == historical[k] for k in ('initial_scene_sha256', 'initial_observation_sha256'))
                observed = fault_evidence(directory, result, c)
                if c['parameters']['enabled']:
                    actions = read(directory/'actions.json'); clean = read(out/arm/(c['reference_case']+'-clean')/'actions.json')
                    start = c['parameters']['start']
                    checks['prefault_actions'] = actions[:start] == clean[:start]
                    checks['first_fault_request'] = (len(actions) <= start or len(clean) <= start
                        or actions[start]['requested'] == clean[start]['requested'])
                elif arm == 'original':
                    checks['original_clean_parity'] = (semantic_trace(directory) == semantic_trace(reference)
                        and all(read(directory/p) == read(reference/p) for p in ('actions.json', 'final_state.json'))
                        and all(result[k] == historical[k] for k in ('success', 'env_steps', 'public_state_queries')))
                if not errors and arm != 'original':
                    try:
                        decisions = binding.decisions(directory, app)
                        repairs = [e for e in logged(directory, 'MONITOR_EVENT') if e['repaired']]
                        limit = 14 if arm == 'xy_regrasp' else 6
                        checks['repair_budget'] = len(repairs) <= 2 and all(0 <= e['repair_steps'] <= limit for e in repairs)
                    except (ValueError, TypeError, KeyError) as exc:
                        errors.append({'stage': 'decision_replay', 'error_type': type(exc).__name__})
            checks['runtime_errors_absent'] = not errors
            valid = all(checks.values())
            table[cid] = {'valid': valid, 'success': bool(valid and result['success']),
                          'steps': result.get('env_steps') if result else None, 'queries': result.get('public_state_queries') if result else None}
            records.append({'arm': arm, 'case': cid, 'supported': True, 'qualified': valid, 'checks': checks,
                'qualified_success': table[cid]['success'], 'runtime_errors': errors, 'observed_fault': observed,
                'decisions': decisions, 'repairs': repairs, 'steps': table[cid]['steps'], 'queries': table[cid]['queries']})
            coverage.add(arm+'/'+cid)
        tables[arm] = table
        group = [r for r in records if r['arm'] == arm]
        summaries[arm] = {'denominator': 16, 'attempted': sum(r['supported'] for r in group),
            'unsupported': sum(not r['supported'] for r in group),
            'invalid_executions': sum(r['supported'] and not r['qualified'] for r in group),
            'clean_successes': sum(r['success'] for cid, r in table.items() if cid.endswith('-clean')),
            'fault_successes': sum(r['success'] for cid, r in table.items() if cid.endswith('-fault')),
            'known_steps': sum(r['steps'] or 0 for r in table.values()), 'known_queries': sum(r['queries'] or 0 for r in table.values())}
    if (len(records) != 64 or len(coverage) != m['limits']['rollout']
            or coverage != {r['path'] for r in snapshot['episode_rows']} or len(list(out.rglob('*-job.json'))) != len(coverage)):
        raise ValueError('unaccounted native attempt or missing planned slot')
    contrasts = []
    for arm, table in tables.items():
        for pair in sorted({c['pair'] for c in m['cases']}):
            for condition in ('clean', 'fault'):
                a, b = [pair+'-'+v+'-'+condition for v in parity.ARMS]
                valid = table[a]['valid'] and table[b]['valid']
                contrasts.append({'arm': arm, 'pair': pair, 'condition': condition, 'both_valid': valid,
                    'snapshot_success': table[a]['success'], 'inline_success': table[b]['success'],
                    'same_action_trace': read(out/arm/a/'actions.json') == read(out/arm/b/'actions.json') if valid else None,
                    'same_public_trace': semantic_trace(out/arm/a) == semantic_trace(out/arm/b) if valid else None})
    episodes = snapshot['episode_rows']
    report = seal({'schema': 'suffix-pair-fixed-controls-audit-v1', 'complete_accounting': True,
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'comparison_valid': all(r['supported'] and r.get('qualified', False) for r in records),
        'records': records, 'summaries': summaries, 'variant_contrasts': contrasts, 'snapshot': snapshot,
        'comparisons': {a: {b: compare(tables[a], tables[b]) for b in ('original', 'xy_regrasp')} for a in ARMS},
        'costs': {'native_attempts': len(episodes), 'model_calls': 0,
                  'known_steps': sum(e['steps'] or 0 for e in episodes), 'known_queries': sum(e['queries'] or 0 for e in episodes),
                  'unknown_cost_attempts': sum(e['steps'] is None or e['queries'] is None for e in episodes)},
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
