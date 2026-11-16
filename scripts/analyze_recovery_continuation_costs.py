"""Describe every fixed-regrasp continuation without inventing counterfactual labels."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new

RUN = ROOT/'runs/recovery-failure-distribution-v1-20261116'
RESULT = ROOT/'results/recovery-failure-distribution-v1-20261116'
PHYSICAL = {'move_to', 'move_to_both', 'set_gripper'}


def physical_calls(trace, repairs):
    indices = [i for r in repairs for i in r['physical_call_indices']]
    if len(indices) != len(set(indices)):
        raise ValueError('overlapping physical recovery witnesses')
    if any(i < 0 or i >= len(trace) or trace[i]['name'] not in PHYSICAL for i in indices):
        raise ValueError('repair witness does not identify a physical call')
    result = []
    for i, call in enumerate(trace):
        if call['name'] not in PHYSICAL:
            continue
        start, end = call['before'][0]['step'], call['after'][0]['step']
        if end < start or any(s['step'] != start for s in call['before']) or any(s['step'] != end for s in call['after']):
            raise ValueError('inconsistent shared physical clock')
        result.append({'trace_index': i, 'primitive': call['name'],
            'arm': call['arguments'].get('arm'), 'start_step': start, 'end_step': end,
            'physical_steps': end-start, 'is_repair': i in indices})
    return result


def source_signature(call):
    return call['primitive'], call['arm']


def clean_reference(call, source_calls, clean_source, clean_total):
    """Observed source-order match, never a counterfactual minimum cost."""
    prior = [c for c in source_calls if c['trace_index'] < call['physical_call_indices'][0]]
    if not prior:
        return {'aligned': False, 'reason': 'no preceding source operation'}
    count = len(prior)
    if count > len(clean_source) or [source_signature(c) for c in prior] != [source_signature(c) for c in clean_source[:count]]:
        return {'aligned': False, 'reason': 'source primitive/arm prefix differs'}
    # Start of the next source call includes any clean repair after this boundary.
    boundary = clean_source[count]['start_step'] if count < len(clean_source) else clean_total
    return {'aligned': True, 'preceding_source_ordinal': count-1,
        'clean_continuation_start_step': boundary,
        'observed_clean_suffix_steps': clean_total-boundary,
        'scope': 'Same ordinal primitive/arm prefix only; states and target arguments need not agree. This is an observed clean cost, not a lower bound or a causal budget label.'}


def analyze():
    proof = verify_seal(read(RESULT/'final-audit.json'))
    catalogue = verify_seal(read(RESULT/'failure-catalogue.json'))
    manifest = verify_seal(read(RUN/'manifest.json'))
    if (not proof['complete_accounting'] or not proof['comparison_valid']
            or proof['manifest_sha256'] != manifest['sha256']
            or proof['terminal_sha256'] != sha(RUN/'results.json')
            or proof['auditor_sha256'] != sha(ROOT/'scripts/run_recovery_failure_distribution.py')
            or catalogue['primary_audit_sha256'] != sha(RESULT/'final-audit.json')
            or catalogue['analysis_sha256'] != sha(ROOT/'scripts/analyze_recovery_failure_distribution.py')):
        raise ValueError('complete valid bound source evidence required')
    for path, expected in proof['raw_inputs'].items():
        if sha(RUN/path) != expected:
            raise ValueError('raw evidence drift')
    rows = {r['case']: r for r in catalogue['rows'] if r['arm'] == 'regrasp'}
    if len(rows) != 48 or set(rows) != {c['id'] for c in manifest['cases']}:
        raise ValueError('all 48 regrasp cases required')
    output = []
    for case in manifest['cases']:
        row, clean = rows[case['id']], rows[case['reference_case']]
        if not row['valid'] or not clean['valid']:
            raise ValueError('invalid execution cannot supply continuation evidence')
        trace = read(ROOT/row['artifact_paths']['public_trace.json'])
        clean_trace = read(ROOT/clean['artifact_paths']['public_trace.json'])
        calls = physical_calls(trace, row['physical_recovery'])
        clean_calls = physical_calls(clean_trace, clean['physical_recovery'])
        if sum(c['physical_steps'] for c in calls) != row['steps']:
            raise ValueError('physical steps not fully covered')
        source = [c for c in calls if not c['is_repair']]
        clean_source = [c for c in clean_calls if not c['is_repair']]
        repairs = []
        for repair in row['physical_recovery']:
            if not repair['physical_call_indices']:
                continue
            reference = clean_reference(repair, source, clean_source, clean['steps'])
            last_index = max(repair['physical_call_indices'])
            after = [c for c in calls if c['trace_index'] > last_index]
            remaining = 50-repair['end_step']
            repairs.append({**repair, 'remaining_horizon': remaining,
                'subsequent_source_steps': sum(c['physical_steps'] for c in after if not c['is_repair']),
                'subsequent_repair_steps': sum(c['physical_steps'] for c in after if c['is_repair']),
                'observed_clean_reference': reference,
                'remaining_minus_observed_clean_suffix': remaining-reference['observed_clean_suffix_steps'] if reference['aligned'] else None})
        # Describe, but do not attribute, paid single-arm moves with little tip motion.
        low_motion = []
        for call in calls:
            if call['primitive'] != 'move_to' or call['physical_steps'] < 2:
                continue
            raw = trace[call['trace_index']]; arm = call['arm']
            a, b = raw['before'][arm], raw['after'][arm]
            displacement = sum((x-y)**2 for x, y in zip(a['tip_pos'], b['tip_pos']))**0.5/a['world_scale']
            if displacement <= 0.0005:
                low_motion.append({**call, 'tip_displacement_m': displacement,
                    'holding_before': a['holding'], 'holding_after': b['holding'],
                    'scope': 'Descriptive <=0.5 mm net tip displacement; orientation/contact work may still be useful.'})
        gains = [g for r in repairs for g in r['attachment_gains_at_call_boundaries']]
        output.append({'case': case['id'], 'program': case['program'], 'condition': case['condition_label'],
            'success': row['success'], 'steps': row['steps'], 'queries': row['queries'],
            'clean_success': clean['success'], 'physical_attachment_gain_during_repair': bool(gains),
            'final_holding_by_arm': [s['holding'] for s in row['final_public_state']],
            'repair_continuations': repairs, 'source_physical_calls': source,
            'low_net_tip_motion_calls': low_motion, 'raw_trace': row['artifact_paths']['public_trace.json']})
    failed = [r for r in output if not r['success']]
    return seal({'schema': 'recovery-continuation-cost-description-v1',
        'audit_sha256': sha(RESULT/'final-audit.json'), 'catalogue_sha256': sha(RESULT/'failure-catalogue.json'),
        'analysis_sha256': sha(__file__), 'cases': output,
        'summary': {'cases': len(output), 'successes': sum(r['success'] for r in output),
            'failed_cases': len(failed), 'failed_at_horizon': sum(r['steps'] == 50 for r in failed),
            'failed_with_repair_attachment_gain': sum(r['physical_attachment_gain_during_repair'] for r in failed)},
        'inherited_costs': proof['costs'], 'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Complete development continuation descriptions. No new recovery efficacy, causal failure attribution, reachability proof, or transfer claim.'})


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); result = analyze(); write_new(a.out, result)
    print(result['summary'])
