"""Native parity of reachability-aware specialization against generic execution."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, original_program
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import TASKS, suite_lock
from repro.skill_groups.compiler import compile_groups as generic_compile
from repro.skill_group_reachability.compiler import compile_groups as revised_compile
from repro.program_learning.analysis import python_cells
from scripts.run_skill_suite_preflight import implementation as native_implementation
from scripts.run_skill_probe_coverage import implementation as coverage_implementation
from scripts.run_skill_groups_preflight import events
from scripts.run_monitor_factorial import execute_one, pair_check

ARMS = ('original', 'generic', 'revised')
STRUCTURE = {'cut_expression': '0', 'max_statements': 8, 'interface_mode': 'sequence'}


def implementation():
    files = [Path(__file__).resolve(), *sorted((ROOT/'repro/skill_group_reachability').glob('*.py'))]
    return {'native': native_implementation(), 'coverage': coverage_implementation(), 'reachability_revision': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def cases():
    first = [('NeedlePick', 1), ('BiPegTransfer', 2), ('ActiveTrack', 0)]
    programs = first+[(t, s) for s in range(3) for t in TASKS if (t, s) not in first]
    return [{'id': f'p{i}-s1450', 'program': i, 'seed': 1450, 'condition': 'clean', 'task': t, 'source': s}
            for i, (t, s) in enumerate(programs)]


def application(parent, arm):
    if arm == 'original': return {'program': parent}
    scope = 'ecm' if parent['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm'
    v = {'id': scope+'_reachability_identity', 'parents': [], 'scope': scope,
         'rationale': 'Exercise early returns and an impossible paired-method guard without changing action arguments.',
         'failure_boundary': 'Hand-written compiler validation fixture; not a learned skill.',
         'applicability': "group.get('scope', '') == '"+scope+"' and method != 'move_to_both'",
         'body': "memory['calls'] = memory.get('calls', 0) + 1\nif features[1] >= 0:\n    if method == 'move_to':\n        memory['moves'] = memory.get('moves', 0) + 1\nif method == 'move_to':\n    print('REACH_MEMORY', memory)\n    return original(args)\nmemory['other'] = memory.get('other', 0) + 1\nprint('REACH_MEMORY', memory)\nreturn original(args)\nmemory['unreachable'] = 1\nreturn original(args)"}
    compile_groups = generic_compile if arm == 'generic' else revised_compile
    return compile_groups(parent, STRUCTURE, [v], {'kind': 'reachability_compiler_preflight', 'parent': parent['sha256']},
                          {'kind': 'fixed', 'version': v['id']})


def memory_trace(dest):
    rows = []
    for message in read(dest/'native_runtime/messages.json'):
        if message.get('role') == 'tool':
            for line in json.loads(message['content']).get('stdout', '').splitlines():
                if line.startswith('REACH_MEMORY '): rows.append(ast.literal_eval(line[len('REACH_MEMORY '):]))
    return rows


def compare(out, rows):
    if not all(r['valid'] for r in rows.values()): return {'valid': False, 'reason': 'invalid_execution'}
    base = rows['original']['result']
    basepath = (out/rows['original']['result_path']).parent
    checks, logs, memories = {}, {}, {}
    for arm in ARMS[1:]:
        row = rows[arm]; result = row['result']; dest = (out/row['result_path']).parent
        pair_check(base, result)
        logs[arm] = ev = events(dest)
        memories[arm] = memory_trace(dest)
        checks[arm] = {
            'physical_parity': base['success'] == result['success'] and base['env_steps'] == result['env_steps']
                and all(read(basepath/f) == read(dest/f) for f in ('actions.json', 'final_state.json')),
            'query_parity': result['public_state_queries'] == base['public_state_queries']+len(ev['entry']),
            'body_dispatch_valid': bool(ev['dispatch']) and all(e['applied'] == (e['method'] != 'move_to_both') for e in ev['dispatch']),
            'memory_count_valid': len(memories[arm]) == sum(e['applied'] for e in ev['dispatch']),
            'group_entries': len(ev['entry']), 'body_attempts': sum(e['applied'] for e in ev['dispatch']), 'body_returns': len(ev['return'])}
    same_events = logs['generic'] == logs['revised']
    same_memory = memories['generic'] == memories['revised']
    required = ('physical_parity', 'query_parity', 'body_dispatch_valid', 'memory_count_valid')
    return {'valid': same_events and same_memory and all(all(c[k] for k in required) for c in checks.values()),
            'same_dispatch_events': same_events, 'same_memory_trace': same_memory, 'checks': checks}


def fixture_coverage(generic, revised):
    before = ast.parse(python_cells(generic['program']['responses'])[0]['code'])
    after = ast.parse(python_cells(revised['program']['responses'])[0]['code'])
    def marker(tree):
        return sum(isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name)
                   and n.value.id == 'memory' and isinstance(n.slice, ast.Constant)
                   and n.slice.value == 'unreachable' for n in ast.walk(tree))
    methods = {s['method'] for s in generic['graph']['sites']}
    names = {n.name for n in after.body if isinstance(n, ast.FunctionDef)}
    paired = 'move_to_both' in methods
    return {'unreachable_marker_before': marker(before), 'unreachable_marker_after': marker(after),
            'paired_method_present': paired,
            'paired_guard_retained_body_absent': (not paired or ('hs_guard_0_move_to_both' in names
                                                and 'hs_version_0_move_to_both' not in names)),
            'static_calls': generic['graph']['static_calls'],
            'unwrapped_native_actions': generic['graph']['unwrapped_native_actions']}


def prepare(out):
    parents, apps, static = {}, {}, {}
    for c in cases():
        parent = original_program(c['source'], c['task']); parents[c['program']] = parent
        for arm in ARMS: apps[(arm, c['id'])] = application(parent, arm)
        static[c['id']] = fixture_coverage(apps[('generic', c['id'])], apps[('revised', c['id'])])
    if not all(v['unreachable_marker_before'] > 0 and v['unreachable_marker_after'] == 0
               and v['paired_guard_retained_body_absent'] for v in static.values()):
        raise ValueError('fixture does not exercise reachability corrections')
    if not any(v['paired_method_present'] for v in static.values()):
        raise ValueError('paired guard not exercised')
    out.mkdir(parents=True, exist_ok=False)
    for i, parent in parents.items(): write_new(out/'parents'/f'{i}.json', parent)
    for (arm, cid), app in apps.items(): write_new(out/'applications'/arm/(cid+'.json'), app)
    write_new(out/'static.json', static)
    m = seal({'schema': 'skill-reachability-preflight-v1', 'implementation': implementation(),
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))},
        'cases': cases(), 'arms': list(ARMS), 'limits': {'rollout': 90, 'model_call': 0},
        'budget_owner': 'skill_reachability_preflight_v1', 'workers': 2, 'watchdog_s': 150, 'model_timeout_s': 75,
        'notes': ['Thirty original programs: ten tasks by three source programs. One scene per program is a compiler validation case, not a learning benchmark.',
                  'Three paid native arms: original, generic group runtime and reachability-aware specialized runtime. The two compiled arms use the exact same identity version.',
                  'The fixture includes early-return tails, an emptied method-dependent suite, and a guard that excludes paired calls while retaining its evaluation. Only memory and logging are added.',
                  'Require exact physical actions/final states versus original and matching queries, dispatch events and memory between compiled arms. Paired calls use original fallback.',
                  'Static coverage proves the fixture exercises unreachable-tail removal and the retained paired guard. This is distinct from the exposed rejected-proposal validation diagnostic.',
                  'Every physical attempt is paid; both compiled arms pay one query per entered group. No model requests or learned-skill benefit claim.',
                  'Stop after three initial programs on any parity failure; otherwise execute the remaining twenty-seven.']})
    write_new(out/'manifest.json', m)
    print(json.dumps({'prepared': True, 'manifest_sha256': m['sha256'], 'limits': m['limits'],
                      'paired_guard_programs': sum(v['paired_method_present'] for v in static.values())}), flush=True)


def run_case(out, m, case, ledger):
    rows = {arm: execute_one(out, m, case, arm, read(out/'applications'/arm/(case['id']+'.json'))['program'], None, ledger)
            for arm in ARMS}
    record = {'case': case, 'rows': rows, 'parity': compare(out, rows)}
    write_new(out/'comparisons'/(case['id']+'.json'), record)
    print(json.dumps({'case': case['id'], 'parity': record['parity']['valid']}), flush=True)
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
            with ThreadPoolExecutor(max_workers=m['workers']) as executor:
                records.extend(executor.map(lambda c: run_case(out, m, c, ledger), batch))
            if not all(r['parity']['valid'] for r in records): break
        complete = len(records) == len(m['cases']) and all(r['parity']['valid'] for r in records)
        report = {'schema': 'skill-reachability-preflight-results-v1', 'status': 'finished' if complete else 'parity_failure',
            'manifest_sha256': m['sha256'], 'completed_programs': len(records),
            'valid_programs': sum(r['parity']['valid'] for r in records),
            'comparison_sha256': {r['case']['id']: sha(out/'comparisons'/(r['case']['id']+'.json')) for r in records},
            'budget': ledger.summary()}
        write_new(out/'results.json', report)
        print(json.dumps({'status': report['status'], 'programs': len(records)}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True); parser.add_argument('--run', action='store_true')
    args = parser.parse_args(); out = args.out.resolve()
    if not out.is_relative_to(ROOT): raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__ == '__main__': main()
