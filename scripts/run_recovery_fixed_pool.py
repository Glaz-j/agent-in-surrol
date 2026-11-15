"""Collect one common paid bank for random/adaptive acquisition diagnostics."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.adaptive_monitor.engine import application, matrix
from repro.recovery_search.fixed_pool import program_pool, condition_pool, REPLAY_SEEDS
from scripts.run_monitor_factorial import NONE, FIXED
from scripts.run_adaptive_monitor_factorial import implementation as base_implementation

PRIOR = 'runs/adaptive-monitor-factorial-v1-20261112'
HISTORICAL_AUDIT = 'results/recovery-winner-ablation-historical-v1-20261115/final-audit.json'
SCENE_SEED = 1703
POOL_SIZE = 12


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'scripts/report_recovery_fixed_pool.py',
             ROOT/'scripts/report_recovery_ablation.py', ROOT/'scripts/report_monitor_factorial.py',
             *[ROOT/'repro/recovery_search'/name for name in
               ('__init__.py', 'fixed_pool.py', 'execution_audit.py')]]
    return {'native_base': base_implementation(),
            'fixed_pool_files': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def make_cases(designs):
    return [{'id': f'bank-p{pid}-s{SCENE_SEED}-{c["id"]}', 'split': 'bank',
             'program': int(pid), 'seed': SCENE_SEED, 'condition': c['id'],
             'condition_group': 'warm' if c['id'] in design['warm_ids'] else 'coverage',
             'parameters': copy.deepcopy(c['parameters']), 'cluster': f'p{pid}-s{SCENE_SEED}'}
            for pid, design in sorted(designs.items()) for c in design['conditions']]


def make_plans(candidates):
    return {f'c{i}_{kind}': {'candidate_index': i, 'policy': copy.deepcopy(policy)}
            for i in range(len(candidates)) for kind, policy in (('none', NONE), ('fixed', FIXED))}


def prepare(out):
    prior = ROOT/PRIOR
    candidates = program_pool(prior, ROOT)
    designs = {str(pid): condition_pool(read(prior/'pools'/f'{pid}.json'), POOL_SIZE) for pid in range(3)}
    cases, plans = make_cases(designs), make_plans(candidates)
    out.mkdir(parents=True, exist_ok=False)
    external = {v['ref']['path']: v['ref']['sha256'] for v in candidates}
    for rel in ['docs/recovery-fixed-pool-protocol-v1.md',
                'results/adaptive-monitor-factorial-v1-20261112/final-audit.json']:
        external[rel] = sha(ROOT/rel)
    prior_audit = read(ROOT/'results/adaptive-monitor-factorial-v1-20261112/final-audit.json')
    if not prior_audit['audit_valid'] or not prior_audit['complete_valid']:
        raise ValueError('complete historical candidate study required')
    inventory = {}
    for p in sorted((ROOT/'runs').glob('*/manifest.json')):
        value = read(p)
        if any(c.get('seed') == SCENE_SEED for c in value.get('cases', []) if isinstance(c, dict)):
            raise ValueError('scene seed already appears in a root manifest: '+p.parent.name)
        inventory[p.relative_to(ROOT).as_posix()] = sha(p)
    write_new(out/'seed-inventory.json', {'seed': SCENE_SEED, 'root_manifests': inventory,
        'scope': 'explicit seeds in inventoried root manifests; task/program exposure remains'})
    write_new(out/'candidates.json', candidates)
    write_new(out/'designs.json', designs)
    write_new(out/'plans.json', plans)
    for pid in range(3):
        source = prior/'parents'/f'{pid}.json'
        external[source.relative_to(ROOT).as_posix()] = sha(source)
        p = prior/'pools'/f'{pid}.json'
        external[p.relative_to(ROOT).as_posix()] = sha(p)
        parent = read(source)
        write_new(out/'parents'/f'{pid}.json', parent)
        for i, candidate in enumerate(candidates):
            app = application(parent, candidate['candidate'], candidate['ref'])
            if 'program' not in app: raise ValueError(f'candidate compilation failed: {i}/{pid}')
            write_new(out/'prepared-applications'/f'c{i}'/f'{pid}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))}
    m = seal({'schema': 'recovery-fixed-pool-v1', 'implementation': implementation(),
        'inputs': inputs, 'external_inputs': external, 'cases': cases, 'arms': list(plans),
        'limits': {'rollout': len(cases)*len(plans), 'model_call': 0},
        'budget_owner': 'recovery_fixed_pool_v1', 'workers': 2, 'watchdog_s': 180, 'model_timeout_s': 75,
        'historical_gate_audit': HISTORICAL_AUDIT, 'replay_seeds': list(REPLAY_SEEDS), 'acquisition_rounds': 3,
        'scope': 'one paid native bank; one adaptive and three random acquisition replays; not three independent LLM searches',
        'cost_scope': 'charge every collected bank episode once, including unused conditions; replay-exposed resources are a separate diagnostic',
        'failure_policy': 'invalid attempts remain charged and in coverage; no automatic retry or within-episode reset',
        'selection_scope': 'historical seed and all eight A/random proposals; no outcome-based candidate filtering'})
    write_new(out/'manifest.json', m)
    print(json.dumps({'prepared': True, 'program_candidates': len(candidates),
        'scene_cases': len(cases), 'variants': len(plans), 'limits': m['limits']}), flush=True)


def verify_inputs(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for p, h in m['inputs'].items():
        if sha(out/p) != h: raise ValueError('frozen bank input drift: '+p)
    for p, h in m['external_inputs'].items():
        if sha(ROOT/p) != h: raise ValueError('historical bank input drift: '+p)
    return m


def gate_record(m):
    p = ROOT/m['historical_gate_audit']
    a = read(p)
    if not a['audit_valid'] or not a['complete_valid'] or not a['instrumentation_physical_parity']:
        raise ValueError('historical ablation has not passed its complete gate')
    if not all(a['historical_reproduction'][k]['exact_physical_parity'] for k in ('original', 'full')):
        raise ValueError('historical physical reproduction differs')
    if a['summaries']['full']['successes'] != 210 or a['summaries']['original']['successes'] != 160:
        raise ValueError('historical winner/base counts differ')
    return {'schema': 'recovery-fixed-pool-admission-v1', 'status': 'historical_gate_passed',
            'manifest_sha256': m['sha256'], 'historical_audit_path': m['historical_gate_audit'],
            'historical_audit_file_sha256': sha(p), 'historical_manifest_sha256': a['manifest_sha256']}


def published(out, filename):
    value = json.loads(subprocess.check_output(['git', 'show', 'origin/main:'+(out/filename).relative_to(ROOT).as_posix()], cwd=ROOT))
    if value != read(out/filename): raise ValueError('publish frozen '+filename+' before bank execution')


def run(out):
    m = verify_inputs(out)
    if read(out/'admission.json') != gate_record(m): raise ValueError('historical admission binding differs')
    published(out, 'manifest.json')
    published(out, 'admission.json')
    candidates, plans = read(out/'candidates.json'), read(out/'plans.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        hashes = {}
        for arm in m['arms']:
            plan = plans[arm]
            candidate = candidates[plan['candidate_index']]
            rows = matrix(out, m, m['cases'], 'evaluation/'+arm, candidate['candidate'],
                          plan['policy'], ledger, candidate['ref'])
            hashes[arm] = sha(out/'matrices/evaluation'/f'{arm}.json')
            write_new(out/'checkpoints'/f'{arm}.json', {'arm': arm, 'cases': len(rows),
                'valid': sum(r['valid'] for r in rows.values()),
                'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values()),
                'matrix_sha256': hashes[arm], 'budget': ledger.summary()})
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'admission_sha256': sha(out/'admission.json'), 'matrix_sha256': hashes, 'budget': ledger.summary()})
    print(json.dumps({'status': 'finished', 'native_attempts': m['limits']['rollout'], 'model_attempts': 0}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    group = p.add_mutually_exclusive_group()
    group.add_argument('--admit', action='store_true')
    group.add_argument('--run', action='store_true')
    args = p.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('bank must be inside repository runs')
    if args.run: run(out)
    elif args.admit: write_new(out/'admission.json', gate_record(verify_inputs(out)))
    else: prepare(out)


if __name__ == '__main__': main()
