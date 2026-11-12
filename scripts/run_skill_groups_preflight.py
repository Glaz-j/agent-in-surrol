"""Native parity for inline group boundaries, memory, and role-based versions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.skill_groups.compiler import compile_groups
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, original_program
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import TASKS, suite_lock
from scripts.run_monitor_factorial import execute_one, pair_check
from scripts.run_skill_roles_preflight import implementation as role_implementation

ARMS = ('original', 'atomic', 'merged', 'observed', 'stateful_noop')
ATOMIC = {'cut_expression': '0', 'max_statements': 1, 'interface_mode': 'sequence'}
MERGED = {'cut_expression': '0', 'max_statements': 8, 'interface_mode': 'sequence'}


def implementation():
    files = [Path(__file__).resolve(), *sorted((ROOT/'repro/skill_groups').glob('*.py'))]
    return {'role_base': role_implementation(), 'group_files': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def application(parent, arm, ref):
    if arm == 'original': return {'program': parent}
    scope = 'ecm' if parent['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm'
    identity = {'id': scope+'_memory_identity', 'parents': [], 'scope': scope,
        'rationale': 'Exercise the native callback and group-local persistent memory while preserving every original action.',
        'failure_boundary': 'Validation fixture only; no learned repair or outcome improvement.', 'applicability': 'True',
        'body': "memory['calls'] = memory.get('calls', 0) + 1\nreturn original(args)"}
    versions = [identity] if arm == 'stateful_noop' else []
    policy = {'kind': 'fixed', 'version': identity['id'] if versions else 'original'} if arm in ('observed', 'stateful_noop') else None
    return compile_groups(parent, ATOMIC if arm == 'atomic' else MERGED, versions, ref, policy)


def events(dest):
    result = {'entry': [], 'dispatch': [], 'return': []}
    for message in read(dest/'native_runtime/messages.json'):
        if message.get('role') != 'tool': continue
        payload = json.loads(message['content'])
        for line in payload.get('stdout', '').splitlines():
            for name in result:
                prefix = 'GROUP_'+name.upper()+' '
                if line.startswith(prefix): result[name].append(json.loads(line[len(prefix):]))
    return result


def compare(out, rows):
    if not all(r['valid'] for r in rows.values()): return {'valid': False, 'reason': 'invalid_execution'}
    baseline = rows['original']['result']
    basepath = (out/rows['original']['result_path']).parent
    checks = {}
    for arm in ARMS[1:]:
        row = rows[arm]
        r = row['result']
        pair_check(baseline, r)
        dest = (out/row['result_path']).parent
        ev = events(dest)
        entries, dispatches, returns = ev['entry'], ev['dispatch'], ev['return']
        observed = arm in ('observed', 'stateful_noop')
        identity = ('ecm' if r['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm')+'_memory_identity'
        expected_version = identity if arm == 'stateful_noop' else 'original'
        index_set = {e['index'] for e in entries}
        checks[arm] = {
            'physical_parity': baseline['success'] == r['success'] and baseline['env_steps'] == r['env_steps'] and
                               all(read(basepath/f) == read(dest/f) for f in ('actions.json', 'final_state.json')),
            'queries_match': r['public_state_queries'] == baseline['public_state_queries']+(len(entries) if observed else 0),
            'entry_valid': [e['index'] for e in entries] == list(range(len(entries))) and all(e['version'] == expected_version
                and (len(e['features']) == 16 and all(math.isfinite(x) for x in e['features']) if observed else e['features'] is None) for e in entries),
            'dispatch_valid': all(e['index'] in index_set and e['version'] == expected_version and e['applied'] == (arm == 'stateful_noop') for e in dispatches),
            'return_valid': len(returns) <= sum(e['applied'] for e in dispatches) and all(e['index'] in index_set and e['version'] == identity for e in returns),
            'group_entries': len(entries), 'action_dispatches': len(dispatches), 'body_attempts': sum(e['applied'] for e in dispatches), 'body_returns': len(returns)}
    required = ('physical_parity', 'queries_match', 'entry_valid', 'dispatch_valid', 'return_valid')
    return {'valid': all(all(c[k] for k in required) for c in checks.values()), 'checks': checks}


def prepare(out):
    first = [('NeedlePick', 1), ('BiPegTransfer', 2), ('ActiveTrack', 0)]
    programs = first+[(t, s) for s in range(3) for t in TASKS if (t, s) not in first]
    cases, parents, apps, coverage = [], {}, {}, {}
    # Complete static native validation before creating the immutable protocol.
    for i, (task, source) in enumerate(programs):
        parent = original_program(source, task)
        parents[i] = parent
        c = {'id': f'p{i}-s1340', 'program': i, 'seed': 1340, 'condition': 'clean', 'task': task, 'source': source}
        cases.append(c)
        ref = {'kind': 'inline_group_preflight', 'parent_program_sha256': parent['sha256']}
        for arm in ARMS:
            app = application(parent, arm, ref)
            apps[(arm, c['id'])] = app
            if arm in ('atomic', 'merged'):
                coverage.setdefault(str(i), {'task': task, 'source': source})[arm] = {k: app['graph'][k] for k in
                    ('static_groups', 'static_calls', 'unique_interfaces', 'direct_native_actions', 'unwrapped_native_actions', 'barriers')}
    out.mkdir(parents=True, exist_ok=False)
    for i, parent in parents.items(): write_new(out/'parents'/f'{i}.json', parent)
    for (arm, cid), app in apps.items(): write_new(out/'applications'/arm/(cid+'.json'), app)
    write_new(out/'coverage.json', coverage)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*.json')}
    m = seal({'schema': 'inline-skill-groups-preflight-v1', 'implementation': implementation(), 'inputs': inputs,
        'cases': cases, 'arms': list(ARMS), 'limits': {'rollout': 150, 'model_call': 0},
        'budget_owner': 'inline_skill_groups_preflight_v1', 'workers': 2, 'watchdog_s': 150, 'model_timeout_s': 75,
        'notes': [
            'Thirty original programs, all ten tasks and three source programs, one new scene per program, five arms.',
            'Native source statements remain inline. Atomic versus merged boundaries change the lifetime of explicit local group memory; they do not lift source variables or assume simulator snapshots restore Python state.',
            'Each dynamic group entry creates its own context, including inside loops and source helpers. API argument expressions execute once in their original order and return their native objects.',
            'Opaque statements remain native and unwrapped action coverage is reported. The structural sequence descriptor is not a claimed dynamic execution order.',
            'Observed and identity-body arms pay one public-state query at the first action of each group. Other arms make no extra robot query.',
            'The stateful identity body increments group memory and calls the original native API through the same callback interface available to generated versions. It is a hand-written validation fixture, not a learned repair.',
            'A body dispatch is an attempt; a missing return at legal native episode termination is not counted as a completed body.',
            'Exact initial states, physical actions, final states, success and task horizons must agree with the original. Stop after the first three programs if any parity check fails.',
            'No model requests and no claim of learned structural, transfer or continual-learning benefit. Those remain required in the following study.']})
    write_new(out/'manifest.json', m)
    print(json.dumps({'prepared': True, 'manifest_sha256': m['sha256'], 'programs': len(cases), 'limits': m['limits']}), flush=True)


def run_case(out, m, c, ledger):
    rows = {arm: execute_one(out, m, c, arm, read(out/'applications'/arm/(c['id']+'.json'))['program'], None, ledger) for arm in ARMS}
    record = {'case': c, 'rows': rows, 'parity': compare(out, rows)}
    write_new(out/'comparisons'/(c['id']+'.json'), record)
    print(json.dumps({'case': c['id'], 'task': c['task'], 'parity': record['parity']}), flush=True)
    return record


def dispatch(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    if any(sha(out/p) != h for p, h in m['inputs'].items()): raise ValueError('input drift')
    if json.loads(subprocess.check_output(['git', 'show', 'origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()], cwd=ROOT)) != m:
        raise ValueError('publish protocol before native execution')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        records = []
        for batch in (m['cases'][:3], m['cases'][3:]):
            with ThreadPoolExecutor(max_workers=m['workers']) as executor: records.extend(executor.map(lambda c: run_case(out, m, c, ledger), batch))
            if not all(r['parity']['valid'] for r in records): break
        complete = len(records) == len(m['cases']) and all(r['parity']['valid'] for r in records)
        report = {'schema': 'inline-skill-groups-preflight-results-v1', 'status': 'finished' if complete else 'parity_failure',
            'manifest_sha256': m['sha256'], 'completed_programs': len(records), 'valid_programs': sum(r['parity']['valid'] for r in records),
            'comparison_sha256': {r['case']['id']: sha(out/'comparisons'/(r['case']['id']+'.json')) for r in records},
            'budget': ledger.summary()}
        write_new(out/'results.json', report)
        print(json.dumps({'status': report['status'], 'programs': len(records)}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--run', action='store_true')
    args = p.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT): raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__ == '__main__': main()
