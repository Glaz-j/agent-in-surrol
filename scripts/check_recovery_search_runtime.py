"""Two zero-model native executions validate independent worker ledger routing."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.recovery_search.engine import matrix, physical_parity
from repro.recovery_search.search_execution_audit import audit
from scripts.run_recovery_independent_search import implementation, execution_config
from scripts.run_recovery_fixed_pool import published
from scripts.run_monitor_runtime_preflight import pair_check
from repro.paired.suite import suite_lock

PILOT = 'runs/recovery-winner-ablation-pilot-v1-20261115'


def prepare(out):
    prior = ROOT/PILOT
    old_manifest = read(prior/'manifest.json')
    case = next(c for c in old_manifest['cases'] if c['program'] == 0 and c['seed'] == 1700 and c['condition_group'] == 'clean')
    out.mkdir(parents=True, exist_ok=False)
    parent_path = prior/'parents/0.json'
    write_new(out/'parents/0.json', read(parent_path))
    old_matrix = prior/'matrices/evaluation/original.json'
    native_case = {**case, 'id': 'ledger-preflight-p0-s1700-clean', 'split': 'preflight'}
    manifest = seal({'schema': 'recovery-search-runtime-preflight-v1', 'implementation': implementation(),
        'checker_sha256': sha(__file__), 'inputs': {'parents/0.json': sha(out/'parents/0.json')},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in (parent_path, old_matrix)},
        'cases': [native_case], 'historical_case': case['id'], 'historical_matrix': old_matrix.relative_to(ROOT).as_posix(),
        'budget_specs': {name: {'owner': 'recovery_search_runtime_'+name+'_v1', 'limits': {'rollout': 1, 'model_call': 0}}
                         for name in ('left', 'right')},
        'search_random_seeds': [28101], 'workers': 1, 'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'infrastructure check on exposed development scene; two native attempts, no model calls, not independent-search evidence'})
    write_new(out/'manifest.json', manifest)
    print(json.dumps({'prepared': True, 'manifest_sha256': manifest['sha256'], 'native_attempts': 2, 'model_attempts': 0}))


def run(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['checker_sha256'] != sha(__file__):
        raise ValueError('preflight implementation differs')
    published(out, 'manifest.json')
    for p, h in m['inputs'].items():
        if sha(out/p) != h: raise ValueError('preflight input differs')
    for p, h in m['external_inputs'].items():
        if sha(ROOT/p) != h: raise ValueError('preflight prior differs')
    with suite_lock(out):
        rows = {}
        for name, spec in m['budget_specs'].items():
            ledger = BudgetLedger(out/'budgets'/name, spec['limits'], owner=spec['owner'], create=True)
            rows[name] = matrix(out, execution_config(m, name), m['cases'], 'preflight/'+name, None, None, ledger, None)
        execution = audit(out, implementation())
        parity = physical_parity(out, rows['left'], rows['right'])
        old = read(ROOT/m['historical_matrix'])[m['historical_case']]
        new = next(iter(rows['left'].values()))
        pair_check(old['result'], new['result'])
        differences = [k for k in ('success', 'env_steps', 'public_state_queries') if old['result'][k] != new['result'][k]]
        for filename in ('actions.json', 'final_state.json'):
            previous = (ROOT/PILOT/old['result_path']).parent/filename
            current = (out/new['result_path']).parent/filename
            if sha(previous) != old['result']['evidence_sha256'][filename]: raise ValueError('historical raw evidence differs')
            if sha(previous) != sha(current): differences.append(filename)
        passed = (parity and not differences and execution['invalid_executions'] == 0 and
                  execution['physical_attempts_verified'] == 2 and execution['model_attempts_verified'] == 0 and
                  execution['pending_at_start'] == 0 and set(execution['budgets']) == {'left', 'right'})
        result = {'schema': 'recovery-search-runtime-preflight-result-v1', 'passed': passed,
                  'manifest_sha256': m['sha256'], 'budget_routing_verified': True,
                  'between_ledger_physical_parity': parity, 'historical_physical_differences': differences,
                  'execution_audit': execution, 'scope': m['scope']}
        write_new(out/'result.json', result)
    print(json.dumps({k: result[k] for k in ('passed', 'between_ledger_physical_parity', 'historical_physical_differences')}))
    return 0 if passed else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('preflight must be inside repository runs')
    if args.run: return run(out)
    prepare(out)
    return 0


if __name__ == '__main__': raise SystemExit(main())
