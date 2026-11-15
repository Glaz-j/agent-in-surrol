"""Verify shadow binding commits against existing native controllers."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_memory.compiler import application
from repro.recovery_rebinding.compiler import plan
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import engine, execution_audit
from scripts import run_recovery_rebinding_controls as previous
from scripts.report_recovery_rebinding_controls import effect
from scripts.run_recovery_fixed_pool import published

SOURCE = ROOT/'runs/recovery-rebinding-controls-v1-20261116'
PROOF = ROOT/'results/recovery-rebinding-controls-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-memory-preflight-v1.md'
ARMS = {'empty': 'instrumented', 'full': 'refresh_all'}


def implementation():
    files = [Path(__file__).resolve(), ROOT/'repro/recovery_memory/__init__.py',
             ROOT/'repro/recovery_memory/compiler.py', ROOT/'repro/recovery_search/execution_audit.py']
    return {'baseline': previous.implementation(), 'memory_preflight': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def compile_app(parent, base, ref, arm):
    edits = [{'statement': m['statement'], 'selected_roots': m['refreshed_bindings'] if arm == 'full' else []}
             for m in plan(parent['responses'])['motions'] if m['recipes']]
    return application(parent, base, ref, edits, endpoint=False)


def prepare(out):
    prior = previous.verify(SOURCE)
    proof = verify_seal(read(PROOF))
    if (not proof['complete_valid'] or proof['manifest_sha256'] != prior['sha256']
            or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(ROOT/'scripts/report_recovery_rebinding_controls.py')):
        raise ValueError('complete baseline audit required; its mechanism gate is not overridden')
    published(PROOF.parent, PROOF.name)
    cases = [c for c in prior['cases'] if c['seed'] == 1802]
    if len(cases) != 6: raise ValueError('six exposed validation cases required')
    base = read(SOURCE/'base.json')
    parents = {i: read(SOURCE/'parents'/f'{i}.json') for i in range(3)}
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = {arm: {i: compile_app(p, base, ref, arm) for i,p in parents.items()} for arm in ARMS}
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'base.json', base)
    for i,p in parents.items(): write_new(out/'parents'/f'{i}.json', p)
    for arm, group in apps.items():
        for i, app in group.items(): write_new(out/'prepared'/arm/f'{i}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    external = [PROOF, PROTOCOL, SOURCE/'manifest.json', SOURCE/'results.json',
                *[SOURCE/'matrices'/f'{arm}.json' for arm in ARMS.values()]]
    write_new(out/'manifest.json', seal({'schema': 'recovery-memory-preflight-v1',
        'implementation': implementation(), 'inputs': inputs, 'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': cases, 'arms': ARMS, 'ref': ref, 'limits': {'rollout': 12, 'model_call': 0},
        'budget_owner': 'recovery_memory_preflight_v1', 'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Empty/full source-binding compiler parity on exposed scenes, no generated predicate or learned recovery benefit.'}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['arms'] != ARMS: raise ValueError('implementation drift')
    for root, files in ((out,m['inputs']), (ROOT,m['external_inputs'])):
        for path,h in files.items():
            if sha(root/path) != h: raise ValueError('frozen input changed')
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original_run = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected native child')
            return original_run([*command[:2], 'repro.recovery_rebinding.episode', *command[3:]], *args, **kwargs)
        hashes = {}
        with patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for arm in ARMS:
                rows = {}
                for case in m['cases']:
                    app = read(out/'prepared'/arm/f"{case['program']}.json")
                    rows[case['id']] = engine.execute_one(out, m, case, arm, app['program'], None, ledger)
                path = out/'matrices'/f'{arm}.json'
                write_new(path, rows)
                hashes[arm] = sha(path)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                      'matrices': hashes, 'budget': ledger.summary()})


def semantic_trace(directory):
    return [{k:v for k,v in e.items() if k != 'wall_s'} for e in read(directory/'public_trace.json')]


def patch_events(directory):
    result = []
    for message in read(directory/'native_runtime/messages.json'):
        if message.get('role') != 'tool': continue
        for line in json.loads(message['content']).get('stdout', '').splitlines():
            if line.startswith('MEMORY_PATCH_EVENT '): result.append(json.loads(line.split(' ',1)[1]))
    return result


def audit(out, destination):
    m, terminal = verify(out), read(out/'results.json')
    if terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']: raise ValueError('terminal differs')
    with patch.object(execution_audit, 'specification', specification):
        execution = execution_audit.audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if budget != terminal['budget'] or budget['unsettled'] or budget['consumed'] != m['limits']:
        raise ValueError('complete twelve-attempt accounting required')
    covered, comparisons = set(), []
    for arm, reference_arm in ARMS.items():
        matrix = out/'matrices'/f'{arm}.json'
        if sha(matrix) != terminal['matrices'][arm]: raise ValueError('matrix changed')
        rows = read(matrix)
        if set(rows) != {c['id'] for c in m['cases']}: raise ValueError('case coverage differs')
        apps = {i: compile_app(read(out/'parents'/f'{i}.json'), read(out/'base.json'), m['ref'], arm) for i in range(3)}
        for i,app in apps.items():
            if digest(json.loads(json.dumps(app))) != digest(read(out/'prepared'/arm/f'{i}.json')):
                raise ValueError('source reconstruction differs')
        for case in m['cases']:
            cid, row, app = case['id'], rows[case['id']], apps[case['program']]
            directory, original = out/arm/cid, SOURCE/reference_arm/cid
            job = read(directory.parent/(cid+'-job.json'))
            result, ref_result = read(directory/'result.json'), read(original/'result.json')
            if (job['program'] != app['program'] or job['case']['seed'] != case['seed'] or job['policy'] is not None
                    or job['scenario_parameters'] != case['parameters'] or row['result'] != result
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']):
                raise ValueError('planned execution differs')
            old = read(SOURCE/'matrices'/f'{reference_arm}.json')[cid]
            if old['result'] != ref_result: raise ValueError('reused baseline result changed')
            for name,h in ref_result['evidence_sha256'].items():
                if sha(original/name) != h: raise ValueError('reused raw evidence changed')
            physical = all(result[k] == ref_result[k] for k in ('success','env_steps','initial_scene_sha256','initial_observation_sha256'))
            physical &= all(read(directory/name) == read(original/name) for name in ('actions.json','final_state.json'))
            query_parity = result['public_state_queries'] == ref_result['public_state_queries'] and semantic_trace(directory) == semantic_trace(original)
            logs = patch_events(directory)
            declared = {b['statement']: b for b in app['memory_interventions']['blocks']}
            sites = [e['statement'] for e in logs]
            if not logs or sites != sorted(set(sites)) or not set(sites) <= set(declared): raise ValueError('invalid patch log coverage')
            for event in logs:
                item = declared[event['statement']]
                if event['selected_roots'] != item['selected_roots'] or any(set(event[k]) != set(item['available_roots']) for k in ('before','fresh','after')):
                    raise ValueError('patch log binding contract differs')
                if any(event['after'][name] != event['fresh' if name in item['selected_roots'] else 'before'][name] for name in item['available_roots']):
                    raise ValueError('selected commit or retained binding differs')
            injection = effect(directory, result, case)
            comparisons.append({'arm': arm, 'case': cid, 'valid': row['valid'], 'success': result['success'],
                'physical_parity': bool(physical), 'query_parity': bool(query_parity),
                'required_query_parity': arm == 'full', 'query_delta': result['public_state_queries']-ref_result['public_state_queries'],
                'logged_sites': len(logs), 'declared_sites': len(declared), 'logged_binding_commits_valid': True,
                'injection_verified': injection['verified']})
            covered.add(arm+'/'+cid)
    if covered != {r['path'] for r in execution['episode_rows']}: raise ValueError('unaccounted episode')
    complete = execution['invalid_executions'] == 0
    passed = complete and all(c['physical_parity'] and c['injection_verified'] and (c['query_parity'] or not c['required_query_parity']) for c in comparisons)
    report = seal({'schema': 'recovery-memory-preflight-audit-v1', 'audit_valid': True, 'complete_valid': complete,
        'preflight_passed': bool(passed), 'comparisons': comparisons, 'manifest_sha256': m['sha256'],
        'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'costs': {'native_attempts': len(covered), 'physical_steps': sum(r['steps'] or 0 for r in execution['episode_rows']),
                  'public_queries': sum(r['queries'] or 0 for r in execution['episode_rows']), 'model_calls': 0},
        'prior_costs': 'Prior 72 controls, 18 physical preflight episodes and original discovery are additional.', 'scope': m['scope']})
    write_new(destination, report)
    print(json.dumps({k:report[k] for k in ('complete_valid','preflight_passed','costs','comparisons')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--run', action='store_true')
    modes.add_argument('--audit', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('repository run required')
    if args.audit:
        destination = args.audit.resolve()
        if not destination.is_relative_to(ROOT/'results'): raise ValueError('repository result required')
        audit(out,destination)
    elif args.run: run(out)
    else: prepare(out)


if __name__ == '__main__': main()
