"""Classify complete paired failures without equating fault schedules with effects."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from scripts import run_recovery_failure_distribution as screen

RUN = ROOT/'runs/recovery-failure-distribution-v1-20261116'
PROOF = ROOT/'results/recovery-failure-distribution-v1-20261116/final-audit.json'


def fault_class(status):
    """A changed open-jaw command may prevent acquisition without a holding loss."""
    if not status['scheduled']['enabled']: return 'clean'
    observed, changed = status['observed_window_steps'], status['changed_command_steps']
    losses = status['holding_loss_steps']
    if not 0 <= changed <= observed: raise ValueError('fault count inconsistency')
    if losses and not observed: raise ValueError('holding loss without an observed fault window')
    if observed == 0: return 'window_not_reached'
    if changed == 0: return 'window_reached_without_command_change'
    if losses: return 'command_changed_with_measured_holding_loss'
    return 'command_changed_without_measured_holding_loss'


def paired_outcome(record, clean):
    if not record['supported'] or not clean['supported']: return 'unsupported'
    if not record['valid'] or not clean['valid']: return 'unknown_invalid_pair'
    if clean['success']:
        return 'both_successful' if record['success'] else 'fault_associated_failure'
    return 'fault_associated_success' if record['success'] else 'both_failed'


def recovery_class(success, witnesses):
    positive = [w for w in witnesses if w['physical_steps'] > 0]
    gains = [g for w in positive for g in w['attachment_gains_at_call_boundaries']]
    if success:
        if gains: return 'completed_with_attachment_gain_during_repair'
        if positive: return 'completed_with_repair_without_measured_attachment_gain'
        return 'completed_without_positive_step_repair'
    if gains: return 'failed_after_attachment_gain_during_repair'
    if positive: return 'failed_after_repair_without_measured_attachment_gain'
    return 'failed_without_positive_step_repair'


def public_transitions(trace):
    gains, losses = [], []
    for index, call in enumerate(trace):
        if call['name'] not in ('move_to', 'move_to_both', 'set_gripper'): continue
        for arm, (before, after) in enumerate(zip(call['before'], call['after'])):
            if before['holding'] == after['holding']: continue
            row = {'arm': arm, 'trace_index': index, 'primitive': call['name'],
                   'before_step': before['step'], 'after_step': after['step']}
            (gains if after['holding'] else losses).append(row)
    return {'attachment_gains_at_call_boundaries': gains, 'attachment_losses_at_call_boundaries': losses,
            'scope': 'Primitive-boundary measurements; within-call holding transitions may be unobserved.'}


def analyze(run=RUN, proof_path=PROOF):
    m = screen.verify(run); proof = verify_seal(read(proof_path))
    if (not proof['complete_accounting'] or proof['manifest_sha256'] != m['sha256']
            or proof['terminal_sha256'] != sha(run/'results.json') or proof['auditor_sha256'] != sha(screen.__file__)):
        raise ValueError('complete frozen screen audit required')
    for path, expected in proof['raw_inputs'].items():
        if sha(run/path) != expected: raise ValueError('audited raw evidence drift')
    index = {(r['arm'], r['case']): r for r in proof['records']}
    expected = {(a, c['id']) for a in m['arms'] for c in m['cases']}
    if len(index) != len(proof['records']) or set(index) != expected:
        raise ValueError('complete unique planned slot coverage required')
    rows, clusters = [], {}
    for c in m['cases']:
        for arm in m['arms']:
            r = index[(arm, c['id'])]; clean = index[(arm, c['reference_case'])]
            entry = {'arm': arm, 'case': c['id'], 'source': c['source'], 'task': c['task'],
                     'scene_seed': c['seed'], 'condition': c['condition_label'], 'supported': r['supported'],
                     'valid': r['valid'], 'success': r['success'] if r['valid'] else None,
                     'steps': r['steps'], 'queries': r['queries'],
                     'paired_outcome': paired_outcome(r, clean) if c['parameters']['enabled'] else 'clean_reference'}
            if not r['supported'] or not r['valid']:
                entry['unavailable_reason'] = 'unsupported' if not r['supported'] else 'invalid_native_execution'
                rows.append(entry); continue
            directory = run/arm/c['id']; trace = read(directory/'public_trace.json')
            result = read(directory/'result.json'); events = read(directory/'gripper-fault-events.json')
            status = read(directory/'gripper-fault-status.json')
            if status != r['fault']: raise ValueError('primary fault witness differs')
            physical = r['physical_recovery']; repairs = r['repairs']
            if len(physical) != len(repairs) or sum(w['physical_steps'] for w in physical) != sum(e['repair_steps'] for e in repairs):
                raise ValueError('primary repair/physical witness coverage differs')
            entry.update(fault_class=fault_class(status), fault_status=status,
                recovery_class=recovery_class(r['success'], physical),
                repair_invocations=len(repairs), positive_step_repairs=sum(w['physical_steps'] > 0 for w in physical),
                repair_steps=sum(w['physical_steps'] for w in physical), physical_recovery=physical,
                public_transitions=public_transitions(trace), final_public_state=trace[-1]['after'],
                artifact_paths={name: (directory/name).relative_to(ROOT).as_posix()
                                for name in ('result.json', 'public_trace.json', 'actions.json', 'gripper-fault-events.json')})
            cluster = (c['task'], c['seed'])
            clusters.setdefault(cluster, []).append({'arm': arm, 'case': c['id'], 'source': c['source'],
                'initial_scene_sha256': result['initial_scene_sha256'],
                'initial_observation_sha256': result['initial_observation_sha256']})
            if c['parameters']['enabled'] and clean['valid']:
                reference = run/arm/c['reference_case']
                same = (read(directory/'actions.json') == read(reference/'actions.json')
                        and read(directory/'final_state.json') == read(reference/'final_state.json'))
                entry['same_actions_and_final_state_as_clean'] = same
                entry['no_changed_command_trace_parity'] = same if status['changed_command_steps'] == 0 else None
            affected = c['parameters']['arm']
            losses = [e['after'][affected]['step'] for e in events
                      if e['before'][affected]['holding'] and not e['after'][affected]['holding']]
            gains = [g for w in physical for g in w['attachment_gains_at_call_boundaries'] if g['arm'] == affected]
            entry['affected_arm_repair_attachment_gains'] = gains
            entry['measured_fault_loss_clocks'] = losses
            entry['repair_attachment_gain_after_last_fault_loss'] = (
                any(g['after_step'] >= max(losses) for g in gains) if losses else None)
            rows.append(entry)
    clean_rows = [r for r in rows if r['condition'] == 'clean']
    faulty = [r for r in rows if r['condition'] != 'clean']
    summaries = {}
    for arm in m['arms']:
        subset = [r for r in faulty if r['arm'] == arm]
        summaries[arm] = {'fault_denominator': len(subset),
            'paired_outcomes': dict(Counter(r['paired_outcome'] for r in subset)),
            'fault_classes': dict(Counter(r.get('fault_class', r.get('unavailable_reason')) for r in subset)),
            'recovery_classes': dict(Counter(r.get('recovery_class', r.get('unavailable_reason')) for r in subset)),
            'clean_denominator': sum(r['arm'] == arm for r in clean_rows),
            'clean_successes': sum(r['success'] is True for r in clean_rows if r['arm'] == arm),
            'no_changed_command_trace_mismatches': [r['case'] for r in subset if r.get('no_changed_command_trace_parity') is False]}
    initial_clusters = [{'task': task, 'scene_seed': seed,
        'identical_initial_scene_and_observation': len({(r['initial_scene_sha256'], r['initial_observation_sha256']) for r in members}) == 1,
        'members': members} for (task, seed), members in sorted(clusters.items())]
    opportunities = []
    for c in m['cases']:
        subset = [r for r in rows if r['case'] == c['id'] and r['arm'] != 'original']
        available = [r for r in subset if r['supported']]
        if not all(r['valid'] for r in available): continue
        if not available or any(r['success'] for r in available): continue
        original = index[('original', c['id'])]; clean = index[('original', c['reference_case'])]
        opportunities.append({'case': c['id'], 'source': c['source'], 'task': c['task'], 'scene_seed': c['seed'],
            'condition': c['condition_label'], 'all_fixed_supported': len(available) == len(m['arms'])-1,
            'original_pair': paired_outcome(original, clean) if c['parameters']['enabled'] else 'clean_reference',
            'controllers': [{k: r[k] for k in ('arm', 'fault_class', 'recovery_class', 'repair_steps', 'steps', 'queries')}
                            for r in available]})
    return seal({'schema': 'fixed-recovery-failure-catalogue-v1',
        'primary_audit_sha256': sha(proof_path), 'manifest_sha256': m['sha256'], 'analysis_sha256': sha(__file__),
        'complete_planned_slots': len(rows), 'primary_comparison_valid': proof['comparison_valid'],
        'rows': rows, 'summaries': summaries, 'initial_task_scene_clusters': initial_clusters,
        'fixed_failure_opportunities': opportunities,
        'costs': proof['costs'], 'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Complete read-only failure catalogue. Whole-controller clean/fault pairing and observed physical events; no natural-slip, local treatment-effect, learned-method or generalization claim.'})


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); report = analyze(); write_new(a.out, report)
    print(json.dumps({'complete_slots': report['complete_planned_slots'], 'summaries': report['summaries'],
                      'fixed_failure_cases': len(report['fixed_failure_opportunities'])}), flush=True)

if __name__ == '__main__': main()
