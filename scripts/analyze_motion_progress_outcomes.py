"""Account for time-window exposure and continuation in every progress-control case."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new

RUN = ROOT/'runs/recovery-motion-progress-control-v1-20261116'
BASE = ROOT/'runs/recovery-failure-distribution-v1-20261116'
PROOF = ROOT/'results/recovery-motion-progress-control-v1-20261116/final-audit.json'
BASE_PROOF = ROOT/'results/recovery-failure-distribution-v1-20261116/final-audit.json'
PHYSICAL = {'move_to', 'move_to_both', 'set_gripper'}


def intervals(trace, total):
    """Both arms share one clock; no positive-duration call may overlap or disappear."""
    result, cursor = [], 0
    for index, event in enumerate(trace):
        if event['name'] not in PHYSICAL:
            continue
        start, stop = event['before'][0]['step'], event['after'][0]['step']
        if (start != cursor or stop < start
                or any(s['step'] != start for s in event['before'])
                or any(s['step'] != stop for s in event['after'])):
            raise ValueError('physical trace has a gap, overlap or inconsistent arm clock')
        result.append({'trace_index': index, 'primitive': event['name'],
            'arm': event['arguments'].get('arm'), 'start': start, 'stop': stop,
            'holding_before': [s['holding'] for s in event['before']],
            'holding_after': [s['holding'] for s in event['after']]})
        cursor = stop
    if cursor != total:
        raise ValueError('physical intervals do not cover all episode steps')
    return result


def fault_exposure(actions, calls, events, status):
    if [a['step'] for a in actions] != list(range(len(actions))):
        raise ValueError('complete physical action sequence required')
    fault = status['scheduled']
    expected = [a['step'] for a in actions if fault['enabled']
        and fault['start_step'] <= a['step'] < fault['stop_step_exclusive']]
    if [e['step'] for e in events] != expected:
        raise ValueError('incomplete fault window observations')
    exposure = []
    for event in events:
        step, arm = event['step'], event['arm']
        if arm != fault['arm']:
            raise ValueError('fault arm differs')
        action = actions[step]; channel = 5*arm+4
        changed = action['requested'][channel] != action['applied'][channel]
        if (event['command_changed'] != changed
                or event['requested_jaw'] != action['requested'][channel]
                or event['applied_jaw'] != action['applied'][channel]):
            raise ValueError('fault witness and executed action differ')
        covering = [c for c in calls if c['start'] <= step < c['stop']]
        if len(covering) != 1:
            raise ValueError('fault step must belong to exactly one physical interval')
        call = covering[0]
        exposure.append({'step': step, 'command_changed': changed,
            'primitive': call['primitive'], 'command_arm': call['arm'],
            'trace_index': call['trace_index'],
            'holding_before': [s['holding'] for s in event['before']],
            'holding_after': [s['holding'] for s in event['after']]})
    losses = [e['step'] for e in events
        if e['before'][e['arm']]['holding'] and not e['after'][e['arm']]['holding']]
    if (status['observed_window_steps'] != len(events)
            or status['changed_command_steps'] != sum(e['command_changed'] for e in exposure)
            or status['holding_loss_steps'] != losses):
        raise ValueError('fault status summary differs from evidence')
    return {'observed_window_steps': len(events),
        'changed_command_steps': sum(e['command_changed'] for e in exposure),
        'holding_loss_steps': losses, 'per_step': exposure}


def episode(directory):
    outcome = read(directory/'result.json')
    trace, actions = read(directory/'public_trace.json'), read(directory/'actions.json')
    calls = intervals(trace, outcome['env_steps'])
    if len(actions) != outcome['env_steps']:
        raise ValueError('action/episode clock mismatch')
    return {'success': outcome['success'], 'steps': outcome['env_steps'],
        'queries': outcome['public_state_queries'], 'physical_intervals': calls,
        'fault': fault_exposure(actions, calls, read(directory/'gripper-fault-events.json'),
            read(directory/'gripper-fault-status.json'))}


def analyze():
    for run, proof_path, auditor in ((RUN, PROOF, 'run_motion_progress_control.py'),
            (BASE, BASE_PROOF, 'run_recovery_failure_distribution.py')):
        proof = verify_seal(read(proof_path))
        manifest = verify_seal(read(run/'manifest.json'))
        if (not proof['complete_accounting'] or not proof['comparison_valid']
                or proof['manifest_sha256'] != manifest['sha256']
                or proof['terminal_sha256'] != sha(run/'results.json')
                or proof['auditor_sha256'] != sha(ROOT/'scripts'/auditor)):
            raise ValueError('complete, bound native evidence required')
        for path, expected in proof['raw_inputs'].items():
            if sha(run/path) != expected:
                raise ValueError('raw evidence drift')
    proof = read(PROOF)
    cases = read(RUN/'manifest.json')['cases']
    records = {r['case']: r for r in proof['records']}
    if len(cases) != 48 or set(records) != {c['id'] for c in cases}:
        raise ValueError('complete 48-case cohort required')
    output = []
    for case in cases:
        cid = case['id']; record = records[cid]
        old, new = episode(BASE/'regrasp'/cid), episode(RUN/'fixed_progress'/cid)
        boundary = record['decision_audit']['first_stop_step']
        old_actions = read(BASE/'regrasp'/cid/'actions.json')
        new_actions = read(RUN/'fixed_progress'/cid/'actions.json')
        prefix = old_actions == new_actions if boundary is None else old_actions[:boundary] == new_actions[:boundary]
        if not prefix or not record['valid'] or new['success'] != record['success']:
            raise ValueError('invalid paired execution')
        stops = record['decision_audit']
        output.append({'case': cid, 'program': case['program'], 'condition': case['condition_label'],
            'baseline': old, 'progress': new,
            'gain': new['success'] and not old['success'],
            'regression': old['success'] and not new['success'],
            'first_stop_step': boundary, 'same_actions_through_first_stop': prefix,
            'first_stop_after_fault_window': None if boundary is None or case['condition_label']=='clean'
                else boundary >= case['parameters']['start']+case['parameters']['duration'],
            'paid_probes': stops['paid_probes'], 'early_stops': stops['holding_stagnation_stops'],
            'zero_step_repeats': stops['zero_step_repeated_target_returns']})
    return seal({'schema': 'motion-progress-outcome-mechanisms-v1',
        'analysis_sha256': sha(__file__), 'audit_sha256': sha(PROOF), 'baseline_audit_sha256': sha(BASE_PROOF),
        'cases': output, 'summary': {'cases': len(output),
            'gains': [r['case'] for r in output if r['gain']],
            'regressions': [r['case'] for r in output if r['regression']],
            'failures': [r['case'] for r in output if not r['progress']['success']],
            'cases_with_stop': sum(r['early_stops'] > 0 for r in output),
            'paid_probes': sum(r['paid_probes'] for r in output),
            'early_stops': sum(r['early_stops'] for r in output),
            'zero_step_repeats': sum(r['zero_step_repeats'] for r in output)},
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Post-hoc description of all 48 audited cases. Full paired-controller outcomes are observed; early yield and repeat suppression are not causally separated. Fixed-clock faults can hit different commands after divergence. No stage-matched robustness, learned policy, source transfer, or continuation-condition learning is established.'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = analyze(); write_new(args.out, result)
    print(result['summary'])
