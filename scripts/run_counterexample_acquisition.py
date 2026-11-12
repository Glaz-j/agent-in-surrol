"""Paid adaptive versus random physical counterexample acquisition.

This supplies the missing search mechanism for monitor coevolution. The fixed
historical pair here isolates acquisition; it does not replace joint A/B search.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from repro.counterexample_search.domain import pool, specification
from repro.counterexample_search.acquisition import choose, select_confirmation
from repro.counterexample_search.evidence import intervention_events, paired_evidence
from repro.monitor_evolution.checkpoints import compile_boundaries
from repro.monitor_learning.learning import runtime_valid
from repro.program_learning.artifacts import read, write_new, sha, digest, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from scripts.run_monitor_factorial import implementation as prior_implementation, pair_check, NONE, FIXED

PRIOR = 'runs/monitor-factorial-v1-20261112'
ARMS = ('adaptive', 'random')


def implementation():
    result = prior_implementation()
    paths = [Path(__file__).resolve(), *sorted((ROOT/'repro/counterexample_search').glob('*.py')),
             ROOT/'repro/efficiency/scenarios.py', ROOT/'repro/deployment/measurement.py']
    result['counterexample_files'] = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}
    return result


def prepare(out):
    out.mkdir(parents=True, exist_ok=False)
    pair = read(ROOT/PRIOR/'seed-pair.json')
    write_new(out/'seed-pair.json', pair)
    external = {str(Path(PRIOR)/'seed-pair.json').replace('\\', '/'): sha(ROOT/PRIOR/'seed-pair.json')}
    for i in range(3):
        p = ROOT/PRIOR/'parents'/f'{i}.json'
        parent = read(p)
        external[p.relative_to(ROOT).as_posix()] = sha(p)
        write_new(out/'parents'/f'{i}.json', parent)
        write_new(out/'pools'/f'{i}.json', pool(parent['task'], parent['max_episode_steps']))
        app = compile_boundaries(parent, pair, {'path': PRIOR+'/seed-pair.json', 'sha256': sha(ROOT/PRIOR/'seed-pair.json')})
        write_new(out/'applications'/f'{i}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))}
    m = seal({'schema': 'counterexample-acquisition-v1', 'implementation': implementation(),
              'inputs': inputs, 'external_inputs': external, 'arms': list(ARMS),
              'programs': [0, 1, 2], 'development_seed': 1280, 'confirmation_seed': 1283,
              'initial_count': 2, 'adaptive_rounds': 6, 'confirm_per_program': 2,
              'random_seed': 712983, 'limits': {'model_call': 0, 'rollout': 108},
              'budget_owner': 'counterexample_acquisition_v1', 'workers': 2, 'watchdog_s': 150,
              'model_timeout_s': 75,
              'notes': [
                  'Three exposed development programs, 53 bounded scenarios each; search arms share twelve initial physical executions.',
                  'Both sides of every pair execute identical compiled action code; only no-intervention versus fixed-check allocation differs.',
                  'Each arm runs six new paired trials per program, without replacement. No cross-arm outcomes enter acquisition.',
                  'Adaptive kernel exploration ranks counterexamples per estimated simulation step; this is not calibrated Bayesian risk.',
                  'Pool coordinates belong to the host acquisition process only; the runtime receives ordinary public observations.',
                  'Fresh-seed confirmation is selected from development only and never fed back into search; it is not held-out-task evaluation.',
                  'Missing alarm output at legal native termination is unknown evidence, never counted as a silent monitor.',
                  'All shared/search/confirmation executions and invalid attempts are charged; no reset inside an episode.',
                  'Historical fixed pair/model cost is a shared input; this acquisition study makes no new Astra request.',
                  'Full adaptive coevolution, learned placement, joint allocation, calibration and transfer remain separate requirements.']})
    write_new(out/'manifest.json', m)
    print(json.dumps({'prepared': True, 'manifest_sha256': m['sha256'], 'limits': m['limits']}))


def execute_one(out, m, program, candidate, seed, label, policy, ledger):
    dest = out/label
    spec = specification(candidate['parameters'], program['task'], program['max_episode_steps'])
    case = {'id': label, 'seed': seed, 'condition': spec['condition']}
    inputs = {'program': program['sha256'], 'case': case, 'policy': policy, 'scenario_sha256': digest(spec)}
    claim = ledger.claim('rollout', digest(inputs))
    jp = dest.parent/(dest.name+'-job.json')
    write_new(jp, {'program': program, 'case': case, 'policy': policy, 'scenario_parameters': candidate['parameters'],
                  'implementation': m['implementation'], 'manifest_sha256': m['sha256'], 'claim': claim,
                  'out': dest.relative_to(ROOT).as_posix(), 'budget_path': (out/'budget').relative_to(ROOT).as_posix(),
                  'budget_limits': m['limits'], 'budget_owner': m['budget_owner'], 'model_timeout_s': m['model_timeout_s']})
    process = run_process([sys.executable, '-m', 'repro.counterexample_search.episode', '--job', str(jp)],
                          ROOT, dest/'process.log', m['watchdog_s'])
    write_new(dest/'process.json', process)
    result = read(dest/'result.json') if (dest/'result.json').exists() else None
    valid = runtime_valid(dest, result, process)
    receipt = {'job_sha256': sha(jp), 'process_sha256': sha(dest/'process.json'),
               'result_sha256': sha(dest/'result.json') if result else None, 'valid': valid}
    write_new(dest/'receipt.json', receipt)
    ledger.settle(claim, status=('completed' if result['success'] else 'task_failure') if valid else 'runtime_error',
                  evidence_sha256=sha(dest/'receipt.json'), costs={
                      'env_steps': result.get('env_steps') if result else None,
                      'public_state_queries': result.get('public_state_queries') if result else None,
                      'episode_wall_s_including_model_wait': result.get('total_wall_s') if result else None})
    return {'valid': valid, 'result': result, 'receipt': receipt,
            'result_path': (dest/'result.json').relative_to(out).as_posix()}


def run_pair(out, m, i, candidate, seed, label, ledger):
    program = read(out/'applications'/f'{i}.json')['program']
    with ThreadPoolExecutor(max_workers=m['workers']) as executor:
        jobs = {name: executor.submit(execute_one, out, m, program, candidate, seed, label+'/'+name, policy, ledger)
                for name, policy in (('control', NONE), ('monitored', FIXED))}
        rows = {name: job.result() for name, job in jobs.items()}
    if all(r['valid'] for r in rows.values()):
        pair_check(rows['control']['result'], rows['monitored']['result'])
    events = intervention_events((out/rows['monitored']['result_path']).parent) if rows['monitored']['valid'] else []
    evidence = paired_evidence(rows['control'], rows['monitored'], events)
    record = {'program': i, 'candidate': candidate['id'], 'seed': seed,
              'rows': rows, 'monitor_events': events, 'evidence': evidence}
    path = out/label/'pair.json'
    write_new(path, record)
    history = {'candidate': candidate['id'], **evidence, 'pair_path': path.relative_to(out).as_posix(), 'pair_sha256': sha(path)}
    print(json.dumps({'pair': label, **evidence}), flush=True)
    return history


def run(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for path, h in m['inputs'].items():
        if sha(out/path) != h: raise ValueError('input drift')
    for path, h in m['external_inputs'].items():
        if sha(ROOT/path) != h: raise ValueError('historical input drift')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        pools = {i: read(out/'pools'/f'{i}.json') for i in m['programs']}
        shared = {}
        for i in m['programs']:
            shared[i] = [run_pair(out, m, i, c, m['development_seed'], f'shared/p{i}/{j}', ledger)
                         for j, c in enumerate(pools[i][:m['initial_count']])]
        histories = {}
        for arm in ARMS:
            histories[arm] = {}
            for i in m['programs']:
                history = list(shared[i])
                horizon = read(out/'parents'/f'{i}.json')['max_episode_steps']
                for step in range(m['adaptive_rounds']):
                    label = f'search/{arm}/p{i}/round{step}'
                    d = choose(pools[i], history, mode=arm, random_seed=m['random_seed']+100*i+step, horizon=horizon)
                    write_new(out/label/'decision.json', d)
                    candidate = next(c for c in pools[i] if c['id'] == d['selected'])
                    history.append(run_pair(out, m, i, candidate, m['development_seed'], label, ledger))
                histories[arm][str(i)] = history
        # Entire confirmation plan is sealed before any fresh-seed execution.
        plan = {arm: {str(i): select_confirmation(histories[arm][str(i)], m['confirm_per_program'])
                      for i in m['programs']} for arm in ARMS}
        write_new(out/'histories.json', histories)
        write_new(out/'confirmation-plan.json', plan)
        confirmation = {}
        for arm in ARMS:
            confirmation[arm] = {}
            for i in m['programs']:
                confirmation[arm][str(i)] = [run_pair(out, m, i, next(c for c in pools[i] if c['id'] == cid),
                    m['confirmation_seed'], f'confirmation/{arm}/p{i}/{j}', ledger)
                    for j, cid in enumerate(plan[arm][str(i)])]
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                  'histories_sha256': sha(out/'histories.json'), 'confirmation_plan_sha256': sha(out/'confirmation-plan.json'),
                  'confirmation': confirmation, 'budget': ledger.summary()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--prepare', action='store_true')
    p.add_argument('--run', action='store_true')
    args = p.parse_args()
    if args.prepare == args.run: p.error('choose prepare or run')
    out = args.out.resolve()
    if args.prepare: prepare(out)
    else: run(out)


if __name__ == '__main__': main()
