"""Full 48-case transparency check of angle-free motion segmentation."""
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
from repro.recovery_interruptible_motion.analysis import collapse, events, semantic
from scripts import run_recovery_failure_distribution as distribution
from scripts.run_grasp_refinement_screen import runtime_errors
from scripts.run_recovery_fixed_pool import published

SOURCE = ROOT/'runs/recovery-failure-distribution-v1-20261116'
PROOF = ROOT/'results/recovery-failure-distribution-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-interruptible-motion-preflight-v2.md'


def implementation():
    files = [Path(__file__), *sorted((ROOT/'repro/recovery_interruptible_motion').glob('*.py')),
        *sorted((ROOT/'repro/recovery_interruptible_motion_v2').glob('*.py'))]
    return {'distribution': distribution.implementation(),
        'segmentation': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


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
    return m


def prepare(out):
    source = prerequisite()
    out.mkdir(parents=True, exist_ok=False)
    for pid in sorted({c['program'] for c in source['cases']}):
        write_new(out/'prepared'/f'{pid}.json', read(SOURCE/'prepared/regrasp'/f'{pid}.json'))
    write_new(out/'manifest.json', seal({'schema': 'interruptible-motion-preflight-v2',
        'implementation': implementation(), 'cases': source['cases'], 'mode': 'chunk_only', 'chunk_steps': 2,
        'limits': {'rollout': 48, 'model_call': 0}, 'budget_owner': 'interruptible_motion_preflight_v2',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in (PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json')},
        'scope': 'All 48 direct-regrasp development cases. Public-API segmentation transparency only; no enabled interruption or learned recovery claim.'}))
    print(json.dumps({'prepared': True, 'native_attempts': 48, 'model_calls': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['cases'] != read(SOURCE/'manifest.json')['cases']
            or m['mode'] != 'chunk_only' or m['chunk_steps'] != 2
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
        return original([*command[:2], 'repro.recovery_interruptible_motion_v2.episode', *command[3:]], *args, **kwargs)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        rows = {}
        with registered(distribution.direct.replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for c in m['cases']:
                program = read(out/'prepared'/f"{c['program']}.json")['program']
                rows[c['id']] = engine.execute_one(out, m, c, 'chunk_only', program, None, ledger)
        write_new(out/'matrix.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'matrix_sha256': sha(out/'matrix.json'), 'budget': ledger.summary()})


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
        cid = c['id']; directory = out/'chunk_only'/cid; reference = SOURCE/'regrasp'/cid
        job = read(directory.parent/(cid+'-job.json')); row = rows[cid]
        result = read(directory/'result.json') if (directory/'result.json').exists() else None
        if (job['program'] != read(out/'prepared'/f"{c['program']}.json")['program']
                or job['case']['seed'] != c['seed'] or job['scenario_parameters'] != c['parameters']
                or job['policy'] is not None or row['result'] != result
                or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']
                or row['result_path'] != f'chunk_only/{cid}/result.json'):
            raise ValueError('planned native attempt differs')
        checks = {'native_valid': row['valid']}; errors = runtime_errors(directory)
        count = segmented = chunks = None
        if row['valid']:
            old = read(reference/'result.json')
            checks['outcome_cost_initial_parity'] = all(result[k] == old[k] for k in (
                'success', 'env_steps', 'public_state_queries', 'initial_scene_sha256', 'initial_observation_sha256'))
            checks['action_final_state_parity'] = all(read(directory/p) == read(reference/p) for p in ('actions.json', 'final_state.json'))
            try:
                ev = events(directory); folded = collapse(read(directory/'public_trace.json'), ev)
                checks['coalesced_public_trace_and_return_parity'] = semantic(folded) == semantic(read(reference/'public_trace.json'))
                count = len(ev); segmented = sum(e['segmented'] for e in ev); chunks = sum(len(e['chunks']) for e in ev)
            except (ValueError, KeyError, TypeError, FileNotFoundError) as exc:
                checks['coalesced_public_trace_and_return_parity'] = False
                errors.append({'stage': 'chunk_reconstruction', 'error_type': type(exc).__name__})
        checks['runtime_errors_absent'] = not errors
        records.append({'case': cid, 'qualified': all(checks.values()), 'checks': checks, 'runtime_errors': errors,
            'original_move_calls': count, 'segmented_calls': segmented, 'native_move_chunks': chunks,
            'success': result.get('success') if result else None, 'steps': result.get('env_steps') if result else None,
            'queries': result.get('public_state_queries') if result else None})
    expected = {'chunk_only/'+c['id'] for c in m['cases']}
    if (len(records) != 48 or {r['path'] for r in snapshot['episode_rows']} != expected
            or len(list(out.rglob('*-job.json'))) != 48):
        raise ValueError('extra or missing native attempt')
    report = seal({'schema': 'interruptible-motion-transparency-audit-v2', 'complete_accounting': True,
        'all_case_parity': all(r['qualified'] for r in records), 'records': records,
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'snapshot': snapshot, 'costs': {'native_attempts': 48, 'model_calls': 0,
            'known_steps': sum(r['steps'] or 0 for r in records), 'known_queries': sum(r['queries'] or 0 for r in records),
            'unknown_cost_attempts': sum(r['steps'] is None or r['queries'] is None for r in records)},
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('complete_accounting', 'all_case_parity', 'costs')}))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())
