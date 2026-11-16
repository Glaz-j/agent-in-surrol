"""Audit all 200 fixed-budget confirmation attempts and paired uncertainty."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.budget_confirmation.study import validate, read, sha
from repro.online_methods.gepa_adapter import attach_policy
from scripts.audit_gepa_development import audit_model_records, add_totals, require
from scripts.audit_budget_pilot import describe


def comparison(base, candidate, pairs):
    keys = ('input_tokens', 'output_tokens')
    known = all(a['tokens'][k]['unknown_records'] == 0 for a in (base, candidate) for k in keys)
    call_gain = candidate['model_calls'] <= .9 * base['model_calls']
    output_gain = (known and candidate['tokens']['output_tokens']['known_sum'] <= .9 * base['tokens']['output_tokens']['known_sum']
                   and candidate['model_calls'] <= base['model_calls']
                   and candidate['tokens']['input_tokens']['known_sum'] <= base['tokens']['input_tokens']['known_sum'])
    quality = not any(p['environment_loss'] or p['protocol_loss'] for p in pairs)
    price_keys = ('uncached_input_tokens', 'cached_input_tokens', 'output_tokens')
    price_known = all(a['tokens'][k]['unknown_records'] == 0 for a in (base, candidate) for k in price_keys)
    deltas = {k: candidate['tokens'][k]['known_sum'] - base['tokens'][k]['known_sum'] for k in price_keys} if price_known else None
    return {'no_paired_new_environment_or_protocol_failure': quality,
            'calls_saving_at_least_10_percent': call_gain,
            'output_saving_at_least_10_percent_without_more_calls_or_input': output_gain,
            'gate_passed': quality and (call_gain or output_gain),
            'reported_cost_bucket_deltas': deltas,
            'componentwise_cost_nonincrease': price_known and all(v <= 0 for v in deltas.values()),
            'strict_saving_requires_positive_price_on_decreased_bucket': True,
            'automatic_expansion': False}


def _audit_evidence(freeze_path, run):
    frozen, run = validate(freeze_path), Path(run)
    summary = read(run / 'summary.json')
    require(summary['status'] == 'completed', 'confirmation incomplete; preserve interruption, do not present complete comparison')
    require(read(run / 'freeze.json') == frozen and summary['freeze_sha256'] == frozen['sha256'], 'freeze differs')
    require(summary['automatic_replacements'] == 0, 'unexpected replacement')
    require(len(summary['attempts']) == len(frozen['cases']) == frozen['new_episodes'], 'missing/extra attempts')
    require({p.name for p in run.iterdir() if p.is_dir()} == {c['id'] for c in frozen['cases']}, 'unaccounted episode directory')
    rows = []
    for case, receipt in zip(frozen['cases'], summary['attempts']):
        parent = run / case['id']
        folder = parent / 'episode'
        method = frozen['methods'][case['method']]
        result, measurement, process = (read(p) for p in (folder / 'result.json', parent / 'measurement.json', parent / 'process.json'))
        require(receipt['case'] == result['case'] == read(parent / 'dispatch.json')['case'] == case, 'case mismatch')
        require(receipt['result_sha256'] == measurement['native_result_sha256'] == sha(folder / 'result.json'), 'result receipt differs')
        require(measurement['protocol_sha256'] == frozen['sha256'], 'measurement freeze differs')
        require(process['exit_code'] == 0 and not process['timed_out'], 'process failure')
        require(not result['provider_failed'] and not result['infrastructure_failed'], 'infrastructure failure')
        require(result['new_online_generation'] and result['candidate'] == method['candidate'], 'policy/replay differs')
        require(result['budget_s'] == 900 and result['model_call_cap'] == 40 and result['max_output_tokens'] == 8192, 'native limits differ')
        for name, checksum in result['evidence_sha256'].items():
            path = (folder / name).resolve()
            require(path.is_relative_to(folder.resolve()) and sha(path) == checksum, 'sealed evidence differs')
        original = (folder / 'native_prompt.txt').read_text(encoding='utf-8')
        require((folder / 'prompt.txt').read_text(encoding='utf-8') == attach_policy(original, method['candidate']), 'native prompt replaced')
        require(result['native_prompt_sha256'] == sha(folder / 'native_prompt.txt') and result['prompt_sha256'] == sha(folder / 'prompt.txt'), 'prompt hash differs')
        expected_config = [{'requested_effort': method['effort'], 'changed_fields': [] if method['effort'] == 'high' else ['extra_body.reasoning_effort']}]
        require(measurement['configuration'] == expected_config and not measurement['observer_visible_to_planner'], 'runtime override differs')
        accounting = result['accounting']
        require(result['model_calls'] == accounting['model_calls'] == receipt['model_calls'] <= 40, 'model call count differs')
        tokens = audit_model_records(folder / 'arbitration', accounting, effort=method['effort'])
        states = read(folder / 'final_state.json')
        success = any(s.get('success', False) for s in states)
        if case['task'] == 'ActiveTrack':
            success = success or any(s['truncated'] and not s['lost'] for s in states)
        require(result['success'] == receipt['success'] == success, 'environment endpoint differs')
        require(result['status'] == receipt['status'] and result['status'] in ('completed', 'malformed', 'timeout'), 'unclassified status')
        physical, protocol = measurement['environment_verdict_time_s'], measurement['protocol_return_time_s']
        require((physical is not None) == success, 'missing/spurious completion time')
        require(protocol is not None and protocol >= 0 and (physical is None or 0 <= physical <= protocol), 'timing order differs')
        require(measurement['endpoint'] == ('fixed_horizon_survival' if case['task'] == 'ActiveTrack' else 'goal_completion'), 'endpoint class differs')
        if success:
            require(0 <= measurement['first_success_step'] <= result['env_steps'], 'invalid completion step')
        rows.append({'case': case, 'result_sha256': sha(folder / 'result.json'),
                     'measurement_sha256': sha(parent / 'measurement.json'), 'process_sha256': sha(parent / 'process.json'),
                     'host_load': read(parent / 'host_load.json'), 'sealed_files': len(result['evidence_sha256']),
                     'success': success, 'protocol_complete': result['status'] == 'completed', 'status': result['status'],
                     'model_calls': result['model_calls'], 'tokens': tokens, 'env_steps': result['env_steps'],
                     'environment_verdict_time_s': physical, 'protocol_return_time_s': protocol,
                     'failure_penalized_endpoint_time_s': min(physical, 900) if success else 900,
                     'model_wait_s': accounting['model_wait_s'], 'execution_s': result['execution_s'], 'process_wall_s': process['wall_s'],
                     'initial_identity': {k: result[k] for k in ('initial_scene_sha256', 'initial_observation_sha256', 'initial_images', 'trajectory_sha256', 'native_prompt_sha256')}})
    arms = {}
    for name in frozen['methods']:
        rs = [r for r in rows if r['case']['method'] == name]
        arms[name] = {'n': len(rs), 'successes': sum(r['success'] for r in rs),
                      'protocol_completions': sum(r['protocol_complete'] for r in rs),
                      'model_calls': sum(r['model_calls'] for r in rs), 'tokens': add_totals([r['tokens'] for r in rs]),
                      'all_attempt_protocol_time_s': describe([r['protocol_return_time_s'] for r in rs]),
                      'all_attempt_process_time_s': describe([r['process_wall_s'] for r in rs]),
                      'successful_goal_time_s': describe([r['environment_verdict_time_s'] for r in rs if r['case']['task'] != 'ActiveTrack']),
                      'all_attempt_goal_time_failure_penalized_at_900s': describe([r['failure_penalized_endpoint_time_s'] for r in rs if r['case']['task'] != 'ActiveTrack']),
                      'active_track': [{'seed': r['case']['seed'], 'success': r['success'], 'horizon_time_s': r['environment_verdict_time_s']} for r in rs if r['case']['task'] == 'ActiveTrack']}
    comparisons = {}
    for name in frozen['methods']:
        if name == 'native_high':
            continue
        pairs = []
        for base in [r for r in rows if r['case']['method'] == 'native_high']:
            case = base['case']
            candidate = next(r for r in rows if r['case']['method'] == name and r['case']['task'] == case['task'] and r['case']['seed'] == case['seed'])
            require(base['initial_identity'] == candidate['initial_identity'], 'paired state/observations/native prompt differ')
            pairs.append({'task': case['task'], 'seed': case['seed'], 'scene_block': case['scene_block'],
                          'native_success': base['success'], 'candidate_success': candidate['success'],
                          'native_calls': base['model_calls'], 'candidate_calls': candidate['model_calls'],
                          'native_protocol_complete': base['protocol_complete'], 'candidate_protocol_complete': candidate['protocol_complete'],
                          'environment_loss': base['success'] and not candidate['success'],
                          'protocol_loss': base['protocol_complete'] and not candidate['protocol_complete'],
                          'protocol_time_delta_s': candidate['protocol_return_time_s'] - base['protocol_return_time_s'],
                          'failure_penalized_endpoint_time_delta_s': candidate['failure_penalized_endpoint_time_s'] - base['failure_penalized_endpoint_time_s']})
        comparisons[name] = {**comparison(arms['native_high'], arms[name], pairs), 'pairs': pairs}
    return {'schema': 'native-fixed-budget-confirmation-audit-v1', 'complete': True,
            'freeze_sha256': frozen['sha256'], 'auditor_sha256': sha(Path(__file__)), 'summary_sha256': sha(run / 'summary.json'),
            'auditor_dependencies_sha256': {p: sha(ROOT / p) for p in ('scripts/audit_gepa_development.py', 'scripts/audit_budget_pilot.py')},
            'new_episodes': len(rows), 'all_attempt_tokens': add_totals([r['tokens'] for r in rows]),
            'rows': rows, 'arms': arms, 'comparisons': comparisons,
            'noninferiority_established': False, 'actual_cost_or_causal_speed_claim': False,
            'upstream_retry_cost_known': False, 'scene_selection_independent_of_optimizer': True,
            'final_confirmation_test': True}


def adoption_gate(comp):
    delta = comp['reported_cost_bucket_deltas']
    return {
        'no_new_environment_or_protocol_losses': comp['no_paired_new_environment_or_protocol_failure'],
        'output_savings_with_no_more_calls_or_input': comp['output_saving_at_least_10_percent_without_more_calls_or_input'],
        'all_reported_cost_buckets_nonincreasing_and_one_decreases': comp['componentwise_cost_nonincrease'] and delta is not None and any(v < 0 for v in delta.values())}


def audit(freeze_path, run):
    from repro.budget_confirmation.statistics import paired_binary
    value = _audit_evidence(freeze_path, run)
    require(value['new_episodes'] == 200, 'confirmation requires all 200 attempts')
    comp = value['comparisons']['native_low']
    adoption = adoption_gate(comp)
    value['adoption_gate'] = adoption
    value['adoption_gate_passed'] = all(adoption.values())
    value['paired_binary_uncertainty'] = {
        'environment': paired_binary(comp['pairs'], 'native_success', 'candidate_success'),
        'protocol': paired_binary(comp['pairs'], 'native_protocol_complete', 'candidate_protocol_complete')}
    value['paired_binary_by_task'] = {
        task: {endpoint: paired_binary([p for p in comp['pairs'] if p['task'] == task], *keys)
               for endpoint, keys in [('environment', ('native_success', 'candidate_success')),
                                      ('protocol', ('native_protocol_complete', 'candidate_protocol_complete'))]}
        for task in sorted({p['task'] for p in comp['pairs']})}
    value['statistics_sha256'] = sha(ROOT / 'repro/budget_confirmation/statistics.py')
    return value


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze', required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    result = audit(args.freeze, args.run)
    with Path(args.out).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({'complete': True, 'new_episodes': result['new_episodes'],
                      'adoption_gate_passed': result['adoption_gate_passed'],
                      'paired_binary_uncertainty': result['paired_binary_uncertainty']}))
