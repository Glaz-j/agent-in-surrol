"""Freeze, execute and audit unchanged replay of all six new native programs."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new, original_program
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_native_sources.registry import registered
from repro.recovery_native_sources.bundle import verify as verify_bundle
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import engine, execution_audit
from scripts import run_recovery_rebinding_controls as native

BUNDLES = ROOT/'results/recovery-fresh-source-bundles-v1-20261116'
PROTOCOL = ROOT/'docs/recovery-fresh-source-replay-v1.md'
MAPPING = {i: (BUNDLES/f'source-{i}.json').relative_to(ROOT).as_posix() for i in (100, 101)}


def implementation():
    paths = [Path(__file__).resolve(), *sorted((ROOT/'repro/recovery_native_sources').glob('*.py')),
             ROOT/'repro/recovery_search/engine.py', ROOT/'repro/recovery_search/execution_audit.py']
    return {'native': native.implementation(),
            'fresh_replay': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def prepare(out):
    cases, parents = [], {}
    with registered(MAPPING) as bundles:
        for source, bundle in bundles.items():
            verify_bundle(bundle)
            for task in ('NeedlePick', 'PegTransfer', 'BiPegTransfer'):
                pid = len(parents)
                parents[pid] = original_program(source, task)
                cases.append({'id': f'source-{source}-{task}', 'program': pid,
                              'source': source, 'task': task, 'seed': bundle['generation_seed'],
                              'parameters': {'trigger_step': 6, 'delta_m': [0, 0, 0]}})
    out.mkdir(parents=True, exist_ok=False)
    for pid, program in parents.items(): write_new(out/'parents'/f'{pid}.json', program)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    external = [PROTOCOL, BUNDLES/'inventory.json', *[ROOT/p for p in MAPPING.values()]]
    write_new(out/'manifest.json', seal({'schema': 'fresh-native-source-replay-v1',
        'implementation': implementation(), 'inputs': inputs,
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': cases, 'sources': {str(k): v for k, v in MAPPING.items()},
        'limits': {'rollout': 6, 'model_call': 0}, 'budget_owner': 'fresh_source_replay_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'All six development sources, unchanged replay; no recovery benefit claim.'}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['limits'] != {'rollout': 6, 'model_call': 0}:
        raise ValueError('implementation or budget drift')
    if m['sources'] != {str(k): v for k, v in MAPPING.items()} or len(m['cases']) != 6:
        raise ValueError('source coverage drift')
    for root, files in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p, h in files.items():
            if sha(root/p) != h: raise ValueError('frozen evidence changed')
    expected = []
    with registered(MAPPING) as bundles:
        for source, bundle in bundles.items():
            verify_bundle(bundle)
            for task in ('NeedlePick', 'PegTransfer', 'BiPegTransfer'):
                pid = len(expected)
                expected.append({'id': f'source-{source}-{task}', 'program': pid,
                                 'source': source, 'task': task, 'seed': bundle['generation_seed'],
                                 'parameters': {'trigger_step': 6, 'delta_m': [0, 0, 0]}})
                if read(out/'parents'/f'{pid}.json') != original_program(source, task):
                    raise ValueError('original source reconstruction differs')
    if m['cases'] != expected: raise ValueError('planned cases differ')
    return m


def run(out):
    m = verify(out)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']:
                raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_native_sources.episode', *command[3:]], *args, **kwargs)
        rows = {}
        with registered(MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for case in m['cases']:
                rows[case['id']] = engine.execute_one(out, m, case, 'original',
                    read(out/'parents'/f"{case['program']}.json"), None, ledger)
        write_new(out/'matrices/original.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'matrix_sha256': sha(out/'matrices/original.json'), 'budget': ledger.summary()})


def semantic_calls(path):
    return [{k: v for k, v in json.loads(line).items() if k not in ('started_at', 'elapsed_s')}
            for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def audit(out, dest):
    m = verify(out)
    with registered(MAPPING), patch.object(execution_audit, 'specification', specification):
        snapshot = execution_audit.audit(out, implementation())
    terminal = read(out/'results.json'); matrix = read(out/'matrices/original.json')
    ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['matrix_sha256'] != sha(out/'matrices/original.json') or terminal['budget'] != ledger):
        raise ValueError('terminal identity differs')
    expected = {c['id'] for c in m['cases']}
    if (set(matrix) != expected or snapshot['claims_at_start'] != 6 or snapshot['pending_at_start']
            or {r['path'] for r in snapshot['episode_rows']} != {'original/'+c for c in expected}
            or len(list(out.rglob('*-job.json'))) != 6):
        raise ValueError('complete attempt coverage required')
    rows = []
    for case in m['cases']:
        cid = case['id']; directory = out/'original'/cid; entry = matrix[cid]
        job = read(directory.parent/(directory.name+'-job.json'))
        parent = read(out/'parents'/f"{case['program']}.json")
        if (job['program'] != parent or job['policy'] is not None
                or job['case']['seed'] != case['seed'] or job['scenario_parameters'] != case['parameters']):
            raise ValueError('execution deviates from planned original replay')
        result = read(directory/'result.json') if (directory/'result.json').exists() else None
        if (entry['result'] != result or entry['receipt'] != read(directory/'receipt.json')
                or entry['valid'] != read(directory/'receipt.json')['valid']
                or entry['result_path'] != f'original/{cid}/result.json'):
            raise ValueError('matrix does not bind executed evidence')
        bundle = read(ROOT/MAPPING[case['source']]); policy = bundle['policies'][case['task']]
        source = ROOT/bundle['source_run']/policy['source_cell_id']; original = read(source/'result.json')
        checks = {'valid_native_replay': bool(entry['valid'])}
        if entry['valid']:
            checks.update({k: result[k] == original[k] for k in ('initial_scene_sha256', 'initial_observation_sha256')})
            checks.update(success=result['success'] == original['environment_success'],
                          physical_steps=result['env_steps'] == original['accounting']['env_steps'],
                          primitive_ledger=semantic_calls(directory/'calls.jsonl') == semantic_calls(source/'runtime/calls.jsonl'))
        rows.append({'case': cid, 'checks': checks, 'parity': all(checks.values()),
                     'success': result.get('success') if result else None,
                     'steps': result.get('env_steps') if result else None})
    proof = seal({'schema': 'fresh-native-source-replay-audit-v1', 'manifest_sha256': m['sha256'],
        'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'complete_accounting': True, 'replay_qualification_passed': all(r['parity'] for r in rows),
        'snapshot': snapshot, 'rows': rows,
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': 'Same-scene primitive-ledger parity only; no source acquisition action traces were available.'})
    write_new(dest, proof)
    print(json.dumps({'qualification': proof['replay_qualification_passed'], 'rows': rows}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--prepare', action='store_true'); group.add_argument('--run', action='store_true')
    group.add_argument('--audit', type=Path)
    args = parser.parse_args(); out = args.out.resolve()
    if args.prepare: prepare(out)
    elif args.run: run(out)
    else: audit(out, args.audit)


if __name__ == '__main__': main()
