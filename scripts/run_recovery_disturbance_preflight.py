"""Freeze, execute and audit 18 infrastructure episodes on exposed scenes."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest, validate_program
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_search import engine
from repro.monitor_learning.learning import runtime_valid
from repro.adaptive_monitor.scenarios import CLEAN, specification as original_specification
from repro.recovery_disturbance.scenarios import specification
from scripts.run_adaptive_monitor_factorial import implementation as native_identity
from scripts.run_recovery_fixed_pool import published

PROTOCOL = ROOT/'docs/recovery-disturbance-preflight-v1.md'
PARENTS = ROOT/'runs/recovery-policy-learning-v1-20261116/parents'
ARMS = {'original': CLEAN, 'zero': {'trigger_step': 6, 'delta_m': [0., 0., 0.]},
        'shift': {'trigger_step': 6, 'delta_m': [.004, 0., 0.]}}


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'repro/recovery_search/engine.py',
             *sorted((ROOT/'repro/recovery_disturbance').glob('*.py'))]
    return {'native': native_identity(), 'disturbance': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def prepare(out):
    parents = {pid: verify_seal(read(PARENTS/f'{pid}.json')) for pid in range(3)}
    for parent in parents.values():
        validate_program(parent, verify_native=True)
        for name in ('zero', 'shift'):
            specification(ARMS[name], parent['task'], parent['max_episode_steps'])
    out.mkdir(parents=True, exist_ok=False)
    for pid, parent in parents.items(): write_new(out/'parents'/f'{pid}.json', parent)
    cases = [{'id': f'p{pid}-s{seed}', 'program': pid, 'seed': seed} for pid in range(3) for seed in (1802, 1803)]
    write_new(out/'manifest.json', seal({'schema': 'recovery-disturbance-preflight-v1',
        'implementation': implementation(), 'protocol_sha256': sha(PROTOCOL),
        'parents': {str(pid): sha(out/'parents'/f'{pid}.json') for pid in parents},
        'cases': cases, 'arms': ARMS, 'limits': {'rollout': 18, 'model_call': 0},
        'budget_owner': 'recovery_disturbance_preflight_v1', 'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Exposed training programs and exposed development seeds. Physical injection/parity only, no learning, generation or transfer claim.'}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['protocol_sha256'] != sha(PROTOCOL) or m['arms'] != ARMS:
        raise ValueError('preflight source or protocol changed')
    for pid, expected in m['parents'].items():
        if sha(out/'parents'/f'{pid}.json') != expected: raise ValueError('source parent changed')
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        hashes = {}
        original_run_process = engine.run_process
        def shifted_process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']:
                raise ValueError('unexpected child executor')
            return original_run_process([*command[:2], 'repro.recovery_disturbance.episode', *command[3:]], *args, **kwargs)
        for arm, parameters in m['arms'].items():
            rows = {}
            for case in m['cases']:
                program = read(out/'parents'/f"{case['program']}.json")
                c = {**case, 'parameters': parameters}
                if arm == 'original':
                    row = engine.execute_one(out, m, c, arm, program, None, ledger)
                else:
                    with patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', shifted_process):
                        row = engine.execute_one(out, m, c, arm, program, None, ledger)
                rows[case['id']] = row
            path = out/'matrices'/f'{arm}.json'
            write_new(path, rows)
            hashes[arm] = sha(path)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                  'matrices': hashes, 'budget': ledger.summary()})


def audit(out, destination):
    m, terminal = verify(out), read(out/'results.json')
    if terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']:
        raise ValueError('terminal binding differs')
    ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'])
    budget = ledger.summary()
    if budget != terminal['budget'] or budget['unsettled'] or budget['consumed'] != m['limits']:
        raise ValueError('complete paid attempt accounting required')
    matrices, claims, attempts = {}, set(), []
    for arm, parameters in m['arms'].items():
        path = out/'matrices'/f'{arm}.json'
        if sha(path) != terminal['matrices'][arm]: raise ValueError('matrix changed')
        rows = read(path)
        if set(rows) != {c['id'] for c in m['cases']}: raise ValueError('case coverage differs')
        matrices[arm] = rows
        for c in m['cases']:
            row = rows[c['id']]
            dest = out/arm/c['id']
            job_path = dest.parent/(dest.name+'-job.json')
            job, process, receipt, result = (read(p) for p in (job_path, dest/'process.json', dest/'receipt.json', dest/'result.json'))
            parent = read(out/'parents'/f"{c['program']}.json")
            spec = (original_specification if arm == 'original' else specification)(parameters, parent['task'], parent['max_episode_steps'])
            expected_case = {'id': f"{arm}/{c['id']}", 'seed': c['seed'], 'condition': spec['condition']}
            claim = verify_seal(job['claim'])
            if (job['program'] != parent or job['case'] != expected_case or job['policy'] is not None
                    or job['scenario_parameters'] != parameters or job['manifest_sha256'] != m['sha256']
                    or job['implementation'] != m['implementation'] or read(dest/'scenario.json') != spec
                    or read(dest/'program.json') != parent or result != row['result']
                    or result['program_sha256'] != parent['sha256'] or result['scenario_sha256'] != digest(spec)
                    or read(ledger.root/(claim['id']+'.claim.json')) != claim
                    or claim['sha256'] in claims
                    or claim['proposal_sha256'] != digest({'program': parent['sha256'], 'case': expected_case,
                                                         'policy': None, 'scenario_sha256': digest(spec)})):
                raise ValueError('native request/provenance differs')
            claims.add(claim['sha256'])
            valid = runtime_valid(dest, result, process)
            expected_receipt = {'job_sha256': sha(job_path), 'process_sha256': sha(dest/'process.json'),
                'result_sha256': sha(dest/'result.json'), 'valid': valid, 'model_result_hashes': {}}
            if receipt != expected_receipt or row['receipt'] != receipt or row['valid'] != valid or result['model_calls'] != 0:
                raise ValueError('native receipt/validity differs')
            for rel, expected in result['evidence_sha256'].items():
                if sha(dest/rel) != expected: raise ValueError('raw evidence changed')
            settlement = verify_seal(read(ledger.root/(claim['id']+'.receipt.json')))
            costs = {'env_steps': result['env_steps'], 'public_state_queries': result['public_state_queries'],
                     'episode_wall_s_including_model_wait': result['total_wall_s']}
            status = ('completed' if result['success'] else 'task_failure') if valid else 'runtime_error'
            if (settlement['claim_sha256'] != claim['sha256'] or settlement['evidence_sha256'] != sha(dest/'receipt.json')
                    or settlement['costs'] != costs or settlement['status'] != status):
                raise ValueError('native settlement differs')
            if arm != 'original' and not {'disturbance-plan.json', 'disturbance-status.json'} <= set(result['evidence_sha256']):
                raise ValueError('disturbance evidence is not bound to the native result')
            attempts.append({'arm': arm, 'case': c['id'], 'valid': valid, 'success': bool(valid and result['success']),
                             'env_steps': result['env_steps'], 'public_state_queries': result['public_state_queries']})
    if claims != {r['claim']['sha256'] for r in budget['attempts']}: raise ValueError('unreported attempts')
    comparisons = []
    for c in m['cases']:
        cid = c['id']
        dirs = {arm: out/arm/cid for arm in m['arms']}
        results = {arm: matrices[arm][cid]['result'] for arm in m['arms']}
        same_initial = all(all(results[a][key] == results['original'][key] for key in
                              ('initial_scene_sha256', 'initial_observation_sha256')) for a in ('zero', 'shift'))
        zero_equal = all(read(dirs['zero']/name) == read(dirs['original']/name) for name in ('actions.json', 'final_state.json'))
        zero_equal &= all(results['zero'][k] == results['original'][k] for k in ('success', 'env_steps', 'public_state_queries'))
        semantic_traces = {arm: [{k:v for k,v in e.items() if k != 'wall_s'} for e in read(dirs[arm]/'public_trace.json')]
                           for arm in ('original', 'zero')}
        zero_equal &= semantic_traces['original'] == semantic_traces['zero']
        statuses = {arm: read(dirs[arm]/'disturbance-status.json') for arm in ('zero', 'shift')}
        facts = {}
        for arm in ('zero', 'shift'):
            status = statuses[arm]
            event = read(dirs[arm]/status['event_file']) if status['event_file'] else None
            trigger = m['arms'][arm]['trigger_step']
            actions = read(dirs[arm]/'actions.json')
            reference = read(dirs['original']/'actions.json')
            prefix_equal = actions[:trigger] == reference[:trigger]
            good = False
            if event is not None and event['reason'] in ('displaced', 'zero_delta_control'):
                delta = np.array(event['position_after'])-event['position_before']
                good = bool(event['step'] == trigger == event['step_after_injection']
                            and event['prior_public_state_queries'] > 0
                            and len(actions) > trigger and len(reference) >= trigger
                            and np.allclose(delta, np.array(m['arms'][arm]['delta_m'])*event['world_scale'], atol=1e-10, rtol=0)
                            and event['goal_before'] == event['goal_after']
                            and all(np.allclose(event[k+'_before'], event[k+'_after'], atol=1e-10, rtol=0)
                                    for k in ('orientation', 'linear_velocity', 'angular_velocity'))
                            and event['applied'] == status['applied'] == (arm == 'shift')
                            and not any(s['holding'] for s in event['public_state_before']))
                if 'disturbance-event.json' not in results[arm]['evidence_sha256']:
                    raise ValueError('event not bound to native result')
            facts[arm] = {'status': status, 'prefix_equal': prefix_equal, 'verified_effect': good}
        comparisons.append({'case': cid, 'same_initial_state': same_initial,
                            'zero_physical_and_query_parity': zero_equal, 'disturbance': facts})
    complete = all(a['valid'] for a in attempts)
    passed = bool(complete and all(c['same_initial_state'] and c['zero_physical_and_query_parity'] and
        all(v['prefix_equal'] and v['verified_effect'] for v in c['disturbance'].values()) for c in comparisons))
    report = seal({'schema': 'recovery-disturbance-preflight-audit-v1', 'audit_valid': True,
        'complete_valid': complete, 'physical_preflight_passed': passed,
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'),
        'auditor_sha256': sha(__file__), 'attempts': attempts, 'comparisons': comparisons,
        'costs': {'native_attempts': len(attempts), 'model_calls': 0,
                  'env_steps': sum(a['env_steps'] for a in attempts),
                  'public_state_queries': sum(a['public_state_queries'] for a in attempts)},
        'scope': 'Infrastructure feasibility on exposed development scenes only; no recovery algorithm or transfer claim.'})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('audit_valid', 'complete_valid', 'physical_preflight_passed', 'costs')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--audit', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('run directory must be in runs')
    if args.run: run(out)
    elif args.audit:
        destination = args.audit.resolve()
        if not destination.is_relative_to(ROOT/'results'): raise ValueError('audit must be in results')
        audit(out, destination)
    else: prepare(out)


if __name__ == '__main__':
    main()
