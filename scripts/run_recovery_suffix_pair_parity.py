"""Freeze and verify unintervened native parity of all source-derived pairs."""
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
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import engine, execution_audit
from repro.recovery_suffix_pairs.constructor import inventory, construct
from scripts import run_fresh_source_replay as replay
from scripts.run_recovery_fixed_pool import published
from scripts.run_recovery_refresh_probe_preflight import semantic_trace
from scripts.run_grasp_refinement_screen import runtime_errors

SOURCE = ROOT/'runs/recovery-fresh-source-replay-v1-20261116'
PROOF = ROOT/'results/recovery-fresh-source-replay-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-suffix-pair-parity-v1.md'
ARMS = ('snapshot', 'inline')


def implementation():
    files = [Path(__file__).resolve(), *sorted((ROOT/'repro/recovery_suffix_pairs').glob('*.py')),
             ROOT/'repro/recovery_suffix_context/dependencies.py',
             ROOT/'scripts/run_recovery_refresh_probe_preflight.py', ROOT/'scripts/run_grasp_refinement_screen.py']
    return {'native': replay.implementation(), 'pair_parity': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def source_proof():
    manifest = replay.verify(SOURCE); proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or not proof['replay_qualification_passed']
            or proof['manifest_sha256'] != manifest['sha256'] or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(replay.__file__)):
        raise ValueError('complete faithful source replay required')
    for name, expected in proof['raw_inputs'].items():
        if sha(SOURCE/name) != expected:
            raise ValueError('source replay raw drift')
    return manifest


def plans():
    previous = source_proof(); records, cases, programs = [], [], {}
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    with registered(replay.MAPPING):
        for c in previous['cases']:
            parent = read(SOURCE/'parents'/f"{c['program']}.json")
            row = {'source_case': c, 'inventory': inventory(parent), 'compilations': []}
            for choice in row['inventory']['candidates']:
                if choice['status'] != 'eligible':
                    continue
                pair_id = c['id']+'-'+choice['id']
                try:
                    app = construct(parent, choice, ref)
                except Exception as exc:
                    row['compilations'].append({'pair': pair_id, 'status': 'rejected',
                                                'error_type': type(exc).__name__, 'reason': str(exc)})
                else:
                    row['compilations'].append({'pair': pair_id, 'status': 'compiled'})
                    cases.append({**c, 'id': pair_id, 'source_case': c['id'], 'allocation': choice})
                    programs[pair_id] = {'snapshot': {'program': parent}, 'inline': app}
            records.append(row)
    return records, cases, programs


def prepare(out):
    records, cases, programs = plans()
    if len(records) != 6 or len(cases) > 4:
        raise ValueError('six-source preflight and maximum four pairs required')
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'inventory.json', records)
    for c in cases:
        for arm in ARMS:
            write_new(out/'prepared'/arm/(c['id']+'.json'), programs[c['id']][arm])
    external = [PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json']
    write_new(out/'manifest.json', seal({'schema': 'recovery-suffix-pair-parity-v1',
        'implementation': implementation(), 'arms': list(ARMS), 'cases': cases,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': 2*len(cases), 'model_call': 0}, 'budget_owner': 'suffix_pair_parity_v1',
        'source_denominator': 6, 'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Unintervened source-transformation parity on exposed generation scenes. No recovery effects, synthesis, transfer or final-test evidence.'}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['arms'] != list(ARMS):
        raise ValueError('implementation or arms changed')
    for root, table in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for path, expected in table.items():
            if sha(root/path) != expected:
                raise ValueError('frozen input changed')
    records, cases, programs = plans()
    if m['cases'] != cases or read(out/'inventory.json') != records or m['limits'] != {'rollout': 2*len(cases), 'model_call': 0}:
        raise ValueError('complete deterministic inventory differs')
    for c in cases:
        for arm in ARMS:
            if read(out/'prepared'/arm/(c['id']+'.json')) != programs[c['id']][arm]:
                raise ValueError('program reconstruction differs')
    return m


def run(out):
    m = verify(out); published(out, 'manifest.json'); published(PROOF.parent, PROOF.name)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']:
                raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_native_sources.episode', *command[3:]], *args, **kwargs)
        matrices = {}
        with registered(replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for arm in ARMS:
                rows = {}
                for c in m['cases']:
                    program = read(out/'prepared'/arm/(c['id']+'.json'))['program']
                    rows[c['id']] = engine.execute_one(out, m, c, arm, program, None, ledger)
                write_new(out/'matrices'/f'{arm}.json', rows); matrices[arm] = sha(out/'matrices'/f'{arm}.json')
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                     'matrices': matrices, 'budget': ledger.summary()})


def audit(out, destination):
    m = verify(out)
    with registered(replay.MAPPING), patch.object(execution_audit, 'specification', specification):
        snapshot = execution_audit.audit(out, implementation())
    terminal = read(out/'results.json'); ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['budget'] != ledger or ledger['unsettled'] or ledger['consumed'] != m['limits']):
        raise ValueError('complete settled native budget required')
    matrices = {a: read(out/'matrices'/f'{a}.json') for a in ARMS}
    for arm, rows in matrices.items():
        if sha(out/'matrices'/f'{arm}.json') != terminal['matrices'][arm] or set(rows) != {c['id'] for c in m['cases']}:
            raise ValueError('matrix coverage differs')
    pairs, coverage = [], set()
    for c in m['cases']:
        cid = c['id']; qualified, errors = {}, {}
        for arm in ARMS:
            directory = out/arm/cid; row = matrices[arm][cid]
            job = read(directory.parent/(cid+'-job.json'))
            actual = read(directory/'result.json') if (directory/'result.json').exists() else None
            if (job['program'] != read(out/'prepared'/arm/(cid+'.json'))['program'] or job['policy'] is not None
                    or job['case']['seed'] != c['seed'] or job['scenario_parameters'] != c['parameters']
                    or row['result'] != actual or row['receipt'] != read(directory/'receipt.json')
                    or row['valid'] != row['receipt']['valid'] or row['result_path'] != f'{arm}/{cid}/result.json'):
                raise ValueError('native execution differs from allocated pair')
            errors[arm] = runtime_errors(directory)
            qualified[arm] = bool(row['valid'] and not errors[arm]); coverage.add(arm+'/'+cid)
        checks = {'both_valid': all(qualified.values())}; boundary = None
        if checks['both_valid']:
            left, right = out/'snapshot'/cid, out/'inline'/cid
            a, b = matrices['snapshot'][cid]['result'], matrices['inline'][cid]['result']
            checks.update({key: a[key] == b[key] for key in ('success', 'env_steps', 'public_state_queries',
                'initial_scene_sha256', 'initial_observation_sha256')})
            checks.update({name: read(left/name) == read(right/name) for name in ('actions.json', 'final_state.json')})
            x, y = semantic_trace(left), semantic_trace(right)
            checks['entire_public_trace'] = x == y
            index = c['allocation']['effect_index']
            expected = ['view_env_state' if e == 'state' else e for e in c['allocation']['effect_prefix']]
            checks['prefix_source_mapping'] = [e['name'] for e in x[:index]] == expected
            reached = len(x) > index and len(y) > index
            checks['boundary_reached'] = reached
            if reached:
                step = x[index]['before'][0]['step']
                checks['boundary_public_state'] = x[index]['before'] == y[index]['before']
                checks['boundary_motion_arguments'] = x[index]['arguments'] == y[index]['arguments']
                checks['boundary_is_motion'] = x[index]['name'] == y[index]['name'] == 'move_to'
                checks['full_physical_prefix'] = read(left/'actions.json')[:step] == read(right/'actions.json')[:step]
                checks['full_public_prefix'] = x[:index] == y[:index]
                boundary = {'trace_index': index, 'step': step, 'public_state': x[index]['before'],
                            'motion_arguments': x[index]['arguments']}
        pairs.append({'case': cid, 'checks': checks, 'parity': all(checks.values()),
                      'runtime_errors': errors, 'boundary': boundary})
    if (coverage != {e['path'] for e in snapshot['episode_rows']} or len(coverage) != m['limits']['rollout']
            or len(list(out.rglob('*-job.json'))) != len(coverage)):
        raise ValueError('unaccounted native attempt')
    episodes = snapshot['episode_rows']
    report = seal({'schema': 'recovery-suffix-pair-parity-audit-v1', 'complete_accounting': True,
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'snapshot': snapshot, 'pairs': pairs, 'all_native_parity': bool(pairs) and all(p['parity'] for p in pairs),
        'source_denominator': 6, 'paired_sources': len({c['program'] for c in m['cases']}),
        'costs': {'native_attempts': len(episodes), 'model_calls': 0,
                  'known_steps': sum(e['steps'] or 0 for e in episodes),
                  'known_queries': sum(e['queries'] or 0 for e in episodes),
                  'unknown_cost_attempts': sum(e['steps'] is None or e['queries'] is None for e in episodes)},
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('all_native_parity', 'paired_sources', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())


if __name__ == '__main__':
    main()
