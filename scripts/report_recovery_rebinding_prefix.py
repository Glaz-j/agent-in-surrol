"""Independent complete-source and native-receipt audit for fixed controls."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest
from repro.program_learning.budget import BudgetLedger
from repro.monitor_learning.learning import runtime_valid
from repro.recovery_disturbance.scenarios import specification
from scripts import run_recovery_rebinding_prefix as study


def effect(dest, result, case):
    status = read(dest/'disturbance-status.json')
    bound = result['evidence_sha256']
    if not {'disturbance-plan.json', 'disturbance-status.json'} <= set(bound): raise ValueError('missing injection evidence binding')
    event = read(dest/status['event_file']) if status['event_file'] else None
    verified = False
    if event and event['reason'] in ('displaced', 'zero_delta_control'):
        delta = np.array(event['position_after'])-event['position_before']
        expected = np.array(case['parameters']['delta_m'])*event['world_scale']
        verified = bool(event['step'] == event['step_after_injection'] == case['parameters']['trigger_step']
                        and np.allclose(delta, expected, atol=1e-10, rtol=0)
                        and event['goal_before'] == event['goal_after']
                        and all(np.allclose(event[k+'_before'], event[k+'_after'], atol=1e-10, rtol=0)
                                for k in ('orientation', 'linear_velocity', 'angular_velocity'))
                        and event['prior_public_state_queries'] > 0
                        and not any(s['holding'] for s in event['public_state_before'])
                        and event['applied'] == status['applied'] == bool(np.any(expected)))
    if event and 'disturbance-event.json' not in bound: raise ValueError('unbound injection event')
    return {'scheduled': status['scheduled'], 'attempted': status['attempted'],
            'applied': status['applied'], 'verified': verified, 'reason': status['reason']}


def audit(out, destination):
    m = study.verify(out, reconstruct=True)
    terminal = read(out/'results.json')
    if terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']: raise ValueError('terminal changed')
    ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'])
    budget = ledger.summary()
    if budget != terminal['budget'] or budget['unsettled'] or budget['consumed'] != m['limits']:
        raise ValueError('complete accounting required')
    references = read(out/'references.json')
    original = {arm: read(study.PREFLIGHT/'matrices'/f'{arm}.json') for arm in ('zero', 'shift')}
    prior_terminal = read(study.SOURCE/'results.json')
    simple_path = study.SOURCE/'matrices/simple.json'
    if sha(simple_path) != prior_terminal['matrices']['simple']:
        raise ValueError('reused simple-controller matrix changed')
    simple = read(simple_path)
    records, claims, comparisons = [], set(), []
    for arm in m['arms']:
        path = out/'matrices'/f'{arm}.json'
        if sha(path) != terminal['matrices'][arm]: raise ValueError('matrix changed')
        rows = read(path)
        if set(rows) != {c['id'] for c in m['cases']}: raise ValueError('case coverage differs')
        for c in m['cases']:
            row, dest = rows[c['id']], out/arm/c['id']
            job_path = dest.parent/(dest.name+'-job.json')
            job, process, receipt, result = (read(p) for p in (job_path, dest/'process.json', dest/'receipt.json', dest/'result.json'))
            app = read(out/'prepared'/arm/f"{c['program']}.json")
            program, policy = app['program'], None
            spec = specification(c['parameters'], program['task'], program['max_episode_steps'])
            case = {'id': f"{arm}/{c['id']}", 'seed': c['seed'], 'condition': spec['condition']}
            claim = verify_seal(job['claim'])
            if (job['program'] != program or job['case'] != case or job['policy'] != policy
                    or job['scenario_parameters'] != c['parameters'] or job['manifest_sha256'] != m['sha256']
                    or job['implementation'] != m['implementation'] or read(dest/'scenario.json') != spec
                    or read(dest/'program.json') != program or result != row['result']
                    or result['program_sha256'] != program['sha256'] or result['scenario_sha256'] != digest(spec)
                    or read(ledger.root/(claim['id']+'.claim.json')) != claim or claim['sha256'] in claims
                    or claim['proposal_sha256'] != digest({'program': program['sha256'], 'case': case,
                                                         'policy': policy, 'scenario_sha256': digest(spec)})):
                raise ValueError('request/provenance differs')
            claims.add(claim['sha256'])
            valid = runtime_valid(dest, result, process)
            expected = {'job_sha256': sha(job_path), 'process_sha256': sha(dest/'process.json'),
                        'result_sha256': sha(dest/'result.json'), 'valid': valid, 'model_result_hashes': {}}
            if receipt != expected or receipt != row['receipt'] or row['valid'] != valid or result['model_calls'] != 0:
                raise ValueError('native receipt differs')
            for rel, expected_sha in result['evidence_sha256'].items():
                if sha(dest/rel) != expected_sha: raise ValueError('raw evidence changed')
            settlement = verify_seal(read(ledger.root/(claim['id']+'.receipt.json')))
            costs = {'env_steps': result['env_steps'], 'public_state_queries': result['public_state_queries'],
                     'episode_wall_s_including_model_wait': result['total_wall_s']}
            status = ('completed' if result['success'] else 'task_failure') if valid else 'runtime_error'
            if (settlement['claim_sha256'] != claim['sha256'] or settlement['evidence_sha256'] != sha(dest/'receipt.json')
                    or settlement['costs'] != costs or settlement['status'] != status): raise ValueError('settlement differs')
            ref = references[c['id']]
            control = original[ref['arm']][ref['case']]
            control_dir = study.PREFLIGHT/ref['arm']/ref['case']
            for rel, expected_sha in control['result']['evidence_sha256'].items():
                if sha(control_dir/rel) != expected_sha: raise ValueError('reused original evidence changed')
            same_initial = all(result[key] == control['result'][key] for key in ('initial_scene_sha256', 'initial_observation_sha256'))
            current_actions, control_actions = read(dest/'actions.json'), read(control_dir/'actions.json')
            prefix_equal = current_actions[:6] == control_actions[:6]
            injection = effect(dest, result, c)
            simple_row = simple[c['id']]
            if not simple_row['valid'] or not all(result[k] == simple_row['result'][k]
                    for k in ('initial_scene_sha256', 'initial_observation_sha256')):
                raise ValueError('reused simple-controller pair differs')
            records.append({'arm': arm, 'case': c['id'], 'condition': c['condition_group'], 'valid': valid,
                            'success': bool(valid and result['success']), 'original_success': control['result']['success'],
                            'simple_success': simple_row['result']['success'],
                            'simple_steps': simple_row['result']['env_steps'],
                            'simple_queries': simple_row['result']['public_state_queries'],
                            **costs, 'injection': injection})
            comparisons.append({'arm': arm, 'case': c['id'], 'same_initial_state': same_initial,
                                'pre_injection_prefix_equal': prefix_equal})
    if claims != {r['claim']['sha256'] for r in budget['attempts']}: raise ValueError('unreported attempt')
    summaries = []
    for arm in m['arms']:
        for condition in ('clean', 'shift'):
            values = [r for r in records if r['arm'] == arm and r['condition'] == condition]
            summaries.append({'arm': arm, 'condition': condition, 'cases': len(values),
                'successes': sum(r['success'] for r in values), 'valid': sum(r['valid'] for r in values),
                'gains': sum(r['success'] and not r['original_success'] for r in values),
                'regressions': sum(not r['success'] and r['original_success'] for r in values),
                'gains_vs_simple': sum(r['success'] and not r['simple_success'] for r in values),
                'regressions_vs_simple': sum(not r['success'] and r['simple_success'] for r in values),
                'step_delta_vs_simple': sum(r['env_steps']-r['simple_steps'] for r in values),
                'query_delta_vs_simple': sum(r['public_state_queries']-r['simple_queries'] for r in values),
                'steps': sum(r['env_steps'] for r in values), 'queries': sum(r['public_state_queries'] for r in values),
                'verified_injections': sum(r['injection']['verified'] for r in values)})
    complete = all(r['valid'] for r in records)
    same_initial = all(c['same_initial_state'] for c in comparisons)
    prior_proof = verify_seal(read(study.PREVIOUS_PROOF))
    parity = bool(prior_proof['complete_valid'] and prior_proof['instrumented_physical_parity'])
    primary_prefix = all(c['pre_injection_prefix_equal'] for c in comparisons)
    primary_injections = all(r['injection']['verified'] for r in records)
    report = seal({'schema': 'recovery-rebinding-prefix-audit-v1', 'audit_valid': True,
        'complete_valid': complete, 'same_initial_states': same_initial, 'reused_instrumented_physical_parity': parity,
        'reused_parity_audit_sha256': sha(study.PREVIOUS_PROOF), 'activation_step': m['activation_step'],
        'reused_simple_matrix_sha256': sha(simple_path),
        'primary_control_prefix_parity': primary_prefix,
        'primary_injections_verified': primary_injections,
        'mechanism_comparison_valid': bool(complete and same_initial and parity and primary_prefix and primary_injections),
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'summaries': summaries, 'records': records, 'comparisons': comparisons,
        'new_costs': {'native_attempts': len(records), 'model_calls': 0,
                      'env_steps': sum(r['env_steps'] for r in records), 'public_state_queries': sum(r['public_state_queries'] for r in records)},
        'prior_costs': {'physical_preflight_attempts': 18, 'original_control_attempts': 72, 'reused_original_episodes': 12,
                        'historical_candidate_discovery': 'Additional upstream cost; see frozen base source provenance.'},
        'scope': m['scope']})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('complete_valid', 'reused_instrumented_physical_parity', 'mechanism_comparison_valid', 'new_costs', 'summaries')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    source, destination = args.root.resolve(), args.out.resolve()
    if not source.is_relative_to(ROOT/'runs') or not destination.is_relative_to(ROOT/'results'):
        raise ValueError('explicit repository evidence roots required')
    audit(source, destination)


if __name__ == '__main__':
    main()
