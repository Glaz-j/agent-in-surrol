"""Complete fixed factorial for failed contact-target refresh and regrasp."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.recovery_native_sources.registry import registered
from repro.recovery_gripper_fault.scenarios import specification, transformed_action
from repro.recovery_grasp_repair.compiler import application
from repro.recovery_contact_refresh.bodies import ARMS, proposal
from repro.recovery_search import execution_audit
from repro.recovery_joint_state.compact import logged
from repro.recovery_grasp_screen.analysis import compare
from scripts import run_grasp_repair_pilot as pilot
from scripts import run_grasp_tolerance_control as tolerance
from scripts import run_gripper_fault_controls as controls
from scripts.run_grasp_refinement_screen import runtime_errors
from scripts.run_recovery_refresh_probe_preflight import semantic_trace
from scripts.analyze_grasp_refinement_controls import recovery_witnesses
from scripts.run_recovery_fixed_pool import published

SOURCE = pilot.SOURCE
TOLERANCE = ROOT/'runs/recovery-grasp-tolerance-control-v1-20261116'
TOL_PROOF = ROOT/'results/recovery-grasp-tolerance-control-v1-20261116/final-audit.json'
WORKSPACE_PROOF = ROOT/'results/recovery-workspace-probe-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-contact-refresh-screen-v1.md'
CONTROL_IMPLEMENTATION = controls.implementation


def implementation():
    files = [Path(__file__), Path(pilot.__file__), Path(tolerance.__file__),
             ROOT/'repro/recovery_grasp_screen/analysis.py', ROOT/'scripts/run_grasp_refinement_screen.py',
             ROOT/'scripts/analyze_grasp_refinement_controls.py', ROOT/'scripts/run_recovery_refresh_probe_preflight.py',
             ROOT/'repro/recovery_grasp_repair/compiler.py', ROOT/'repro/recovery_joint_state/compact.py',
             *sorted((ROOT/'repro/recovery_contact_refresh').glob('*.py'))]
    return {'controls': CONTROL_IMPLEMENTATION(), 'tolerance': tolerance.implementation(),
            'contact_refresh': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prerequisite():
    prior = pilot.prerequisite()
    with tolerance.context(): m = pilot.verify(TOLERANCE, reconstruct=True)
    proof = verify_seal(read(TOL_PROOF)); base = verify_seal(read(TOL_PROOF.parent/'base-audit.json'))
    native_path = TOL_PROOF.parent/'native-audit.json'; native = verify_seal(read(native_path))
    runtime = verify_seal(read(TOL_PROOF.parent/'runtime-audit.json'))
    if (not proof['complete_accounting'] or not proof['comparison_valid'] or not proof['valid_program_execution']
            or proof['auditor_sha256'] != sha(tolerance.__file__) or proof['manifest_sha256'] != m['sha256']
            or proof['base_audit_sha256'] != sha(TOL_PROOF.parent/'base-audit.json')
            or proof['runtime_audit_sha256'] != sha(TOL_PROOF.parent/'runtime-audit.json')
            or base['native_audit_sha256'] != sha(native_path)
            or native['manifest_sha256'] != m['sha256'] or native['terminal_sha256'] != sha(TOLERANCE/'results.json')
            or runtime['primary_audit_sha256'] != sha(native_path) or not runtime['valid_program_execution']
            or m['cases'] != prior['cases'] or len(prior['cases']) != 6):
        raise ValueError('complete valid fixed comparator required')
    for path, expected in native['raw_inputs'].items():
        if sha(TOLERANCE/path) != expected: raise ValueError('tolerance raw evidence drift')
    workspace = verify_seal(read(WORKSPACE_PROOF))
    if not workspace['complete_accounting'] or not workspace['comparison_valid']:
        raise ValueError('completed observational diagnostic required')
    return prior


def applications(cases, ref):
    apps = {}
    with registered(pilot.replay.MAPPING):
        for arm in ARMS:
            p = proposal(arm)
            for pid in sorted({c['program'] for c in cases}):
                parent = read(controls.SOURCE/'parents'/f'{pid}.json')
                base = read(SOURCE/'prepared/xy'/f'{pid}.json')
                apps[(arm, pid)] = application(parent, base, ref, body=p['body'], monitor=p['monitor'])
    return apps


def prepare(out):
    prior = prerequisite(); ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = applications(prior['cases'], ref)
    if len(apps) != 12: raise ValueError('all twelve applications must compile')
    out.mkdir(parents=True, exist_ok=False)
    for (arm, pid), app in apps.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    external = [PROTOCOL, pilot.PROOF, SOURCE/'manifest.json', SOURCE/'results.json', TOL_PROOF,
                TOL_PROOF.parent/'base-audit.json', TOL_PROOF.parent/'native-audit.json',
                TOL_PROOF.parent/'runtime-audit.json', TOLERANCE/'manifest.json', TOLERANCE/'results.json', WORKSPACE_PROOF]
    write_new(out/'manifest.json', seal({'schema': 'contact-refresh-factorial-v1',
        'implementation': implementation(), 'cases': prior['cases'], 'arms': list(ARMS), 'ref': ref,
        'proposals': {a: proposal(a) for a in ARMS}, 'planned_slots': 24,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': 24, 'model_call': 0}, 'budget_owner': 'contact_refresh_factorial_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Fixed 2-by-2 contact endpoint refresh/regrasp screen, three exposed source-100 programs and six cases. No learned method, new independent scenes or local matched-intervention claim.'}))
    print(json.dumps({'compiled_applications': len(apps), 'native_attempts': 24, 'model_calls': 0}), flush=True)


def verify(out, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['cases'] != read(SOURCE/'manifest.json')['cases']
            or m['arms'] != list(ARMS) or m['limits'] != {'rollout': 24, 'model_call': 0} or m['planned_slots'] != 24
            or m['proposals'] != {a: proposal(a) for a in ARMS}): raise ValueError('frozen complete schedule drift')
    for root, table in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for path, expected in table.items():
            if sha(root/path) != expected: raise ValueError('frozen input drift')
    if reconstruct:
        for (arm, pid), app in applications(m['cases'], m['ref']).items():
            if app != read(out/'prepared'/arm/f'{pid}.json'): raise ValueError('compiled application drift')
    return m


def run(out):
    prerequisite(); verify(out, reconstruct=True); published(out, 'manifest.json')
    with ExitStack() as stack:
        for name, value in (('verify', verify), ('implementation', implementation), ('ARMS', ARMS)):
            stack.enter_context(patch.object(controls, name, value))
        controls.run(out)


def same_execution(directory, reference):
    a, b = (read(d/'result.json') for d in (directory, reference))
    return (all(a[k] == b[k] for k in ('success', 'env_steps', 'public_state_queries',
                                      'initial_scene_sha256', 'initial_observation_sha256'))
            and all(read(directory/p) == read(reference/p) for p in ('actions.json', 'final_state.json'))
            and semantic_trace(directory) == semantic_trace(reference))


def audit(out, destination):
    prerequisite(); m = verify(out, reconstruct=True)
    with registered(pilot.replay.MAPPING), patch.object(execution_audit, 'specification', specification), \
            patch.object(execution_audit, 'transformed_action', transformed_action):
        snapshot = execution_audit.audit(out, implementation())
    terminal = read(out/'results.json'); ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['budget'] != ledger or ledger['unsettled'] or ledger['consumed'] != m['limits']):
        raise ValueError('complete settled accounting required')
    records, tables, summaries, coverage = [], {}, {}, set()
    for arm in ARMS:
        path = out/'matrices'/f'{arm}.json'; rows = read(path); table = {}
        if sha(path) != terminal['matrices'][arm] or set(rows) != {c['id'] for c in m['cases']}:
            raise ValueError('complete matrix differs')
        for c in m['cases']:
            cid = c['id']; directory = out/arm/cid; app = read(out/'prepared'/arm/f"{c['program']}.json")
            row = rows[cid]; job = read(directory.parent/(cid+'-job.json'))
            result = read(directory/'result.json') if (directory/'result.json').exists() else None
            if (job['program'] != app['program'] or job['policy'] is not None or job['case']['seed'] != c['seed']
                    or job['scenario_parameters'] != c['parameters'] or row['result'] != result
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']
                    or row['result_path'] != f'{arm}/{cid}/result.json'):
                raise ValueError('native attempt differs from compiled application')
            checks = {'native_valid': row['valid']}; errors = runtime_errors(directory)
            repairs = []; witnesses = []; decisions = fault = None
            baseline_parity = clean_parity = None
            if row['valid']:
                historical = read(SOURCE/'xy'/cid/'result.json')
                checks['same_initial'] = all(result[k] == historical[k] for k in ('initial_scene_sha256', 'initial_observation_sha256'))
                fault = controls.fault_evidence(directory, result, c)
                if c['parameters']['enabled']:
                    actions = read(directory/'actions.json'); clean = read(out/arm/(c['reference_case']+'-clean')/'actions.json')
                    start = c['parameters']['start']
                    checks['prefault_parity'] = actions[:start] == clean[:start]
                    checks['first_fault_request'] = len(actions) <= start or len(clean) <= start or actions[start]['requested'] == clean[start]['requested']
                if arm in ('endpoint', 'regrasp'):
                    reference = SOURCE/'xy'/cid if arm == 'endpoint' else TOLERANCE/'regrasp_xy'/cid
                    baseline_parity = same_execution(directory, reference)
                elif not c['parameters']['enabled']:
                    baseline = 'regrasp' if arm.startswith('regrasp') else 'endpoint'
                    clean_parity = same_execution(directory, out/baseline/cid)
                if not errors:
                    try:
                        decisions = controls.binding.decisions(directory, app)
                        repairs = [e for e in logged(directory, 'MONITOR_EVENT') if e['repaired']]
                        cap = 14 if proposal(arm)['regrasp_enabled'] else 6
                        checks['recovery_budget'] = len(repairs) <= 2 and all(0 <= e['repair_steps'] <= cap for e in repairs)
                        witnesses = recovery_witnesses(directory, repairs)
                    except (ValueError, KeyError, TypeError) as exc:
                        errors.append({'stage': 'recovery_replay', 'error_type': type(exc).__name__})
            checks['runtime_errors_absent'] = not errors
            valid = all(checks.values())
            table[cid] = {'valid': valid, 'success': bool(valid and result['success']),
                'steps': result.get('env_steps') if result else None, 'queries': result.get('public_state_queries') if result else None}
            records.append({'arm': arm, 'case': cid, 'qualified': valid, 'checks': checks, 'runtime_errors': errors,
                'qualified_success': table[cid]['success'], 'steps': table[cid]['steps'], 'queries': table[cid]['queries'],
                'historical_baseline_parity': baseline_parity, 'clean_trace_parity': clean_parity,
                'repairs': repairs, 'physical_recovery': witnesses, 'binding_decisions': decisions, 'fault': fault})
            coverage.add(arm+'/'+cid)
        tables[arm] = table
        summaries[arm] = {'denominator': 6, 'invalid_executions': sum(not r['valid'] for r in table.values()),
            'clean_successes': sum(r['success'] for cid, r in table.items() if cid.endswith('-clean')),
            'fault_successes': sum(r['success'] for cid, r in table.items() if cid.endswith('-fault')),
            'known_steps': sum(r['steps'] or 0 for r in table.values()), 'known_queries': sum(r['queries'] or 0 for r in table.values())}
    if (len(coverage) != 24 or coverage != {r['path'] for r in snapshot['episode_rows']}
            or len(list(out.rglob('*-job.json'))) != 24): raise ValueError('unaccounted attempt or missing slot')
    baselines_valid = all(r['historical_baseline_parity'] is True for r in records if r['arm'] in ('endpoint', 'regrasp'))
    clean_parity_valid = all(r['clean_trace_parity'] is True for r in records
                             if 'tracked' in r['arm'] and r['case'].endswith('-clean'))
    comparisons = {a: {b: compare(tables[a], tables[b]) for b in ('endpoint', 'regrasp')} for a in ARMS}
    report = seal({'schema': 'contact-refresh-factorial-audit-v1', 'complete_accounting': True,
        'comparison_valid': all(r['qualified'] for r in records) and baselines_valid,
        'historical_baselines_reproduced': baselines_valid, 'new_arms_preserve_clean_traces': clean_parity_valid,
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'records': records, 'summaries': summaries, 'comparisons': comparisons, 'snapshot': snapshot,
        'transfer_screen_candidates': [a for a in ARMS if 'tracked' in a and baselines_valid and clean_parity_valid
                                       and comparisons[a]['regrasp']['transfer_screen_warranted']],
        'costs': {'native_attempts': 24, 'model_calls': 0, 'known_steps': sum(r['steps'] or 0 for r in records),
            'known_queries': sum(r['queries'] or 0 for r in records),
            'unknown_cost_attempts': sum(r['steps'] is None or r['queries'] is None for r in records)},
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('comparison_valid', 'summaries', 'costs', 'transfer_screen_candidates')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())

if __name__ == '__main__': main()
