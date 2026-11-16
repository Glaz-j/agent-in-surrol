"""Fixed stagnation-aware motion control on the complete 48-case cohort."""
import argparse
from pathlib import Path
import sys
from unittest.mock import patch
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_native_sources.registry import registered
from repro.recovery_gripper_fault.scenarios import specification, transformed_action
from repro.recovery_search import engine, execution_audit
from repro.recovery_motion_progress.analysis import replay, load_events
from scripts import run_interruptible_motion_preflight_v2 as qualification
from repro.recovery_grasp_screen.analysis import compare
from scripts import run_recovery_failure_distribution as distribution
from scripts.run_grasp_refinement_screen import runtime_errors
from scripts.run_recovery_fixed_pool import published

SOURCE = ROOT/'runs/recovery-failure-distribution-v1-20261116'
PROOF = ROOT/'results/recovery-failure-distribution-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-motion-progress-control-v1.md'
QUALIFIED = ROOT/'runs/recovery-interruptible-motion-preflight-v2-20261116'
QUALIFICATION_PROOF = ROOT/'results/recovery-interruptible-motion-preflight-v2-20261116/final-audit.json'


def implementation():
    files = [Path(__file__), *sorted((ROOT/'repro/recovery_motion_progress').glob('*.py'))]
    return {'qualification': qualification.implementation(),
        'progress': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prerequisite():
    m = distribution.verify(SOURCE)
    proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or not proof['comparison_valid']
            or proof['manifest_sha256'] != m['sha256'] or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(distribution.__file__)):
        raise ValueError('complete valid fixed-controller study required')
    for path, expected in proof['raw_inputs'].items():
        if sha(SOURCE/path) != expected:
            raise ValueError('source evidence drift')
    qualified = qualification.verify(QUALIFIED)
    ready = verify_seal(read(QUALIFICATION_PROOF))
    if (not ready['complete_accounting'] or not ready['all_case_parity']
            or ready['manifest_sha256'] != qualified['sha256']
            or ready['terminal_sha256'] != sha(QUALIFIED/'results.json')
            or ready['auditor_sha256'] != sha(qualification.__file__)
            or len(ready['records']) != 48 or not all(r['qualified'] for r in ready['records'])):
        raise ValueError('all 48 transparency comparisons must pass before progress control')
    for path, expected in ready['raw_inputs'].items():
        if sha(QUALIFIED/path) != expected: raise ValueError('qualification evidence drift')
    return m


def prepare(out):
    source = prerequisite()
    out.mkdir(parents=True, exist_ok=False)
    for pid in sorted({c['program'] for c in source['cases']}):
        write_new(out/'prepared'/f'{pid}.json', read(SOURCE/'prepared/regrasp'/f'{pid}.json'))
    write_new(out/'manifest.json', seal({'schema': 'motion-progress-control-v1',
        'implementation': implementation(), 'cases': source['cases'], 'mode': 'fixed_progress', 'chunk_steps': 2,
        'limits': {'rollout': 48, 'model_call': 0}, 'budget_owner': 'motion_progress_control_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in (PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json', QUALIFICATION_PROOF, QUALIFIED/'manifest.json', QUALIFIED/'results.json')},
        'scope': 'Complete fixed-rule development comparison. Paid holding probes, early stagnation yields and unchanged-pose repeat suppression; no generated program or transfer claim.'}))
    print(json.dumps({'prepared': True, 'native_attempts': 48, 'model_calls': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['cases'] != read(SOURCE/'manifest.json')['cases']
            or m['mode'] != 'fixed_progress' or m['chunk_steps'] != 2
            or m['limits'] != {'rollout': 48, 'model_call': 0}):
        raise ValueError('frozen implementation or schedule drift')
    for root, table in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for path, expected in table.items():
            if sha(root/path) != expected:
                raise ValueError('frozen evidence drift')
    for pid in {c['program'] for c in m['cases']}:
        if read(out/'prepared'/f'{pid}.json') != read(SOURCE/'prepared/regrasp'/f'{pid}.json'):
            raise ValueError('fixed regrasp application changed')
    return m


def run(out):
    prerequisite(); m = verify(out); published(out, 'manifest.json')
    original = engine.run_process
    def process(command, *args, **kwargs):
        if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']:
            raise ValueError('unexpected native worker')
        return original([*command[:2], 'repro.recovery_motion_progress.episode', *command[3:]], *args, **kwargs)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        rows = {}
        with registered(distribution.direct.replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for c in m['cases']:
                program = read(out/'prepared'/f"{c['program']}.json")['program']
                rows[c['id']] = engine.execute_one(out, m, c, 'fixed_progress', program, None, ledger)
        write_new(out/'matrix.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'matrix_sha256': sha(out/'matrix.json'), 'budget': ledger.summary()})


def baseline_rows(cases):
    proof = verify_seal(read(PROOF))
    rows = {r['case']: {'valid': r['valid'], 'success': r['success'], 'steps': r['steps'], 'queries': r['queries']}
            for r in proof['records'] if r['arm']=='regrasp'}
    if set(rows) != {c['id'] for c in cases}: raise ValueError('complete fixed reference required')
    return rows


def audit(out, destination):
    prerequisite(); m = verify(out)
    with registered(distribution.direct.replay.MAPPING), patch.object(execution_audit, 'specification', specification), patch.object(execution_audit, 'transformed_action', transformed_action):
        snapshot = execution_audit.audit(out, implementation())
    rows = read(out/'matrix.json'); terminal = read(out/'results.json')
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['matrix_sha256'] != sha(out/'matrix.json') or terminal['budget'] != budget
            or budget['unsettled'] or budget['consumed'] != m['limits'] or set(rows) != {c['id'] for c in m['cases']}):
        raise ValueError('complete native accounting required')
    records = []
    for c in m['cases']:
        cid = c['id']; directory = out/'fixed_progress'/cid; reference = SOURCE/'regrasp'/cid
        job = read(directory.parent/(cid+'-job.json')); row = rows[cid]
        result = read(directory/'result.json') if (directory/'result.json').exists() else None
        if (job['program'] != read(out/'prepared'/f"{c['program']}.json")['program']
                or job['case']['seed'] != c['seed'] or job['scenario_parameters'] != c['parameters']
                or job['policy'] is not None or row['result'] != result
                or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']
                or row['result_path'] != f'fixed_progress/{cid}/result.json'):
            raise ValueError('planned native attempt differs')
        checks = {'native_valid': row['valid']}; errors = runtime_errors(directory)
        decision = None
        if row['valid']:
            old = read(reference/'result.json')
            checks['initial_state_parity'] = all(result[k] == old[k] for k in ('initial_scene_sha256', 'initial_observation_sha256'))
            try:
                decision = replay(read(directory/'public_trace.json'), load_events(directory))
                checks['decisions_replay'] = decision['all_decisions_replayed']
                actions, base_actions = read(directory/'actions.json'), read(reference/'actions.json')
                boundary = decision['first_stop_step']
                if boundary is None:
                    checks['no_stop_keeps_physical_behavior'] = actions == base_actions and read(directory/'final_state.json') == read(reference/'final_state.json')
                else:
                    checks['prefix_before_first_stop_unchanged'] = actions[:boundary] == base_actions[:boundary]
                checks['all_added_queries_accounted'] = result['public_state_queries'] == sum(e['name'] == 'view_env_state' for e in read(directory/'public_trace.json'))
            except (ValueError, KeyError, TypeError, FileNotFoundError) as exc:
                checks['decisions_replay'] = False
                errors.append({'stage': 'progress_replay', 'error_type': type(exc).__name__})
        checks['runtime_errors_absent'] = not errors
        records.append({'case': cid, 'valid': all(checks.values()), 'checks': checks, 'runtime_errors': errors,
            'decision_audit': decision, 'success': bool(result and all(checks.values()) and result.get('success')),
            'steps': result.get('env_steps') if result else None, 'queries': result.get('public_state_queries') if result else None})
    expected = {'fixed_progress/'+c['id'] for c in m['cases']}
    if (len(records) != 48 or {r['path'] for r in snapshot['episode_rows']} != expected
            or len(list(out.rglob('*-job.json'))) != 48):
        raise ValueError('extra or missing native attempt')
    report = seal({'schema': 'fixed-motion-progress-control-audit-v1', 'complete_accounting': True,
        'comparison_valid': all(r['valid'] for r in records), 'records': records,
        'comparison': compare({r['case']: r for r in records}, baseline_rows(m['cases'])),
        'successes': sum(r['success'] for r in records),
        'condition_successes': {condition: sum(r['success'] for r,c in zip(records,m['cases']) if c['condition_label']==condition) for condition in ('clean','fault14','fault22','fault30')},
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'snapshot': snapshot, 'costs': {'native_attempts': 48, 'model_calls': 0,
            'known_steps': sum(r['steps'] or 0 for r in records), 'known_queries': sum(r['queries'] or 0 for r in records),
            'unknown_cost_attempts': sum(r['steps'] is None or r['queries'] is None for r in records)},
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('complete_accounting', 'comparison_valid', 'successes', 'condition_successes', 'costs')}))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())
