"""Read-only review of native online failures and available motion feedback."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from scripts.profile_native_online import ROOT, analyze_episode, read, sha, require


def motion_checks(entry):
    """Read only the actual API return, never recorder before/after snapshots."""
    returned = entry.get('returned') or {}
    if not isinstance(returned, dict):
        return {}
    result = returned.get('log', {}).get('result', {})
    if entry['name'] == 'move_to':
        results = {entry['arguments'].get('arm', 0): result}
    elif entry['name'] == 'move_to_both':
        results = {0: result.get('first', {}), 1: result.get('second', {})}
    else:
        return {}
    return {arm: {k: value.get(k) for k in ('reached', 'angle_reached', 'final_dist', 'steps_used')}
            for arm, value in results.items()}


def public_events(trace):
    """Post-hoc descriptor, not a learned guard or a counterfactual intervention."""
    previous = None
    events = []
    for index, entry in enumerate(trace):
        name = entry['name']
        if name == 'view_env_state':
            continue
        returned = entry.get('returned') or {}
        if not isinstance(returned, dict):
            previous = None
            continue
        if name == 'set_gripper' and entry['arguments'].get('close') is True and previous:
            old_index, old, checks = previous
            arm = entry['arguments'].get('arm', 0)
            check = checks.get(arm)
            prior_return = old.get('returned') or {}
            states = prior_return.get('states', [prior_return.get('state', {})])
            terminal = (prior_return.get('terminated', False) or prior_return.get('truncated', False)
                        or any(s.get('success', False) for s in states))
            if check and not terminal and (check['reached'] is False or check['angle_reached'] is False):
                events.append({'motion_trace_index': old_index, 'closure_trace_index': index,
                               'arm': arm, 'motion_name': old['name'], 'motion_feedback': check,
                               'motion_end_step': prior_return.get('step'), 'closure_end_step': returned.get('step'),
                               'closure_steps_used': returned.get('log', {}).get('result', {}).get('steps_used'),
                               'closure_grasp_constraint': returned.get('log', {}).get('result', {}).get('grasp_constraint'),
                               'evidence_scope': 'return available inside generated Python before gripper closure; not necessarily inspected by model before closure'})
        previous = (index, entry, motion_checks(entry))
    return events


def review():
    run = ROOT / 'runs/confirmation-main-v1-20261112'
    profile_path = ROOT / 'results/native-online-profile-v1-20261116/profile.json'
    audit_path = ROOT / 'results/efficiency-recovery-20261112/confirmation-main-final-audit.json'
    profile, manifest, prior = read(profile_path), read(run / 'manifest.json'), read(audit_path)
    require(sha(run / 'manifest.json') == profile['sources']['manifest_file_sha256'], 'manifest changed')
    require(sha(audit_path) == profile['sources']['prior_audit_sha256'], 'prior audit changed')
    historical = {e['id']: e for e in prior['episodes']}
    published = {e['id']: e for e in profile['episodes']}
    cases = [c for c in manifest['cases'] if c['policy'] == 'online']
    require(len(cases) == 136 and len({c['id'] for c in cases}) == 136, 'cohort differs')
    rows = []
    for case in cases:
        episode, calls = analyze_episode(case, historical[case['id']], run)
        require(episode == published[case['id']], 'profile changed')
        folder = run / case['id']
        result = read(folder / 'result.json')
        trace = read(folder / 'public_trace.json')
        events = public_events(trace)
        states = read(folder / 'final_state.json')
        fault = episode['infrastructure_fault']
        category = ('provider_after_observed_success' if episode['observed_success'] else 'provider_before_known_endpoint') if fault else ('success' if episode['observed_success'] else 'environment_failure')
        row = {**episode, 'category': category, 'public_contract_events': events,
               'public_trace_sha256': sha(folder / 'public_trace.json'), 'model_call_cap_exhausted': episode['model_calls'] >= result['max_model_calls'],
               'final_state_summary': [{k: s.get(k) for k in ('arm', 'step', 'steps_left', 'holding', 'success', 'terminated', 'truncated', 'object_pos', 'desired_goal', 'goal_dist')} for s in states]}
        if category != 'success':
            row['finish_summary_model_authored_not_causal_ground_truth'] = result.get('finish')
            row['motion_timeline'] = [{'trace_index': i, 'name': t['name'], 'arguments': t['arguments'],
                                      'public_motion_checks': motion_checks(t),
                                      'public_return_step': (t.get('returned') or {}).get('step'),
                                      'public_gripper_result': (t.get('returned') or {}).get('log', {}).get('result') if t['name'] == 'set_gripper' else None}
                                     for i, t in enumerate(trace) if t['name'] != 'view_env_state']
        rows.append(row)
    groups = {}
    for group in ('native_normal', 'native_stress'):
        rs = [r for r in rows if r['group'] == group]
        categories = Counter(r['category'] for r in rs)
        groups[group] = {'n': len(rs), 'categories': dict(categories),
                         'observed_environment_successes': sum(r['observed_success'] for r in rs),
                         'protocol_completed': sum(r['status'] == 'completed' for r in rs),
                         'both_success_and_protocol_complete': sum(r['observed_success'] and r['status'] == 'completed' for r in rs),
                         'event_episodes_by_category': dict(Counter(r['category'] for r in rs if r['public_contract_events'])),
                         'event_count': sum(len(r['public_contract_events']) for r in rs)}
    return {'schema': 'native-online-failure-review-v1', 'new_model_calls': 0, 'new_rollouts': 0,
            'profile_sha256': sha(profile_path), 'reviewer_sha256': sha(Path(__file__)),
            'profiler_sha256': sha(ROOT / 'scripts/profile_native_online.py'),
            'verified_episodes': len(rows), 'verified_sealed_files': sum(r['sealed_files_checked'] for r in rows),
            'groups': groups, 'rows': rows, 'event_rule_selected_post_hoc': True,
            'counterfactual_success_gain_established': False, 'new_algorithm_validated': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    value = review()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({'verified_episodes': value['verified_episodes'], 'groups': value['groups']}))
