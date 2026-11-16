"""Describe actual recovery target changes after the complete frozen screen."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from scripts import run_recovery_contact_refresh_screen as screen


def endpoint_changes(trace, repairs, witnesses, *, regrasp_enabled):
    if len(repairs) != len(witnesses): raise ValueError('complete recovery witnesses required')
    repair_calls = {i for w in witnesses for i in w['physical_call_indices']}
    rows = []
    for event, witness in zip(repairs, witnesses):
        row = {'start_step': event['step'], 'physical_steps': event['repair_steps'],
               'physical_call_indices': witness['physical_call_indices']}
        indices = witness['physical_call_indices']
        if not indices:
            rows.append({**row, 'kind': 'no_positive_step_call'}); continue
        first = indices[0]
        candidates = [i for i in range(first) if trace[i]['name'] == 'move_to' and i not in repair_calls]
        if not candidates: raise ValueError('source move absent')
        source_index = candidates[-1]; source = trace[source_index]; recovery = trace[first]
        arm = source['arguments']['arm']; state = recovery['before'][arm]
        if source['after'][0]['step'] != event['step'] or state['step'] != event['step']:
            raise ValueError('source and recovery do not share the recorded boundary clock')
        target = source['arguments']['xyz']; scale = state['world_scale']
        missing = (regrasp_enabled and source['arguments']['gripper'] < 0 and not state['holding']
                   and state['steps_left'] >= 10 and target[2]-state['grasp_point'][2] > .008*scale)
        row.update(source_trace_index=source_index, arm=arm, kind='missing_grasp_regrasp' if missing else 'endpoint')
        if not missing:
            if len(indices) != 1 or recovery['name'] != 'move_to' or recovery['arguments']['arm'] != arm:
                raise ValueError('endpoint branch must be one same-arm move')
            actual = recovery['arguments']['xyz']; live = state['grasp_point']
            if actual != target and actual != live: raise ValueError('endpoint is neither original nor fresh public grasp')
            for key in ('gripper', 'target_angle', 'tol', 'step_clip'):
                if recovery['arguments'][key] != source['arguments'][key]:
                    raise ValueError('endpoint changed another action argument')
            after = recovery['after'][arm]
            row.update(original_target_world=target, executed_target_world=actual,
                current_grasp_world=live, target_changed=actual != target,
                executed_target_is_current_grasp=actual == live,
                target_change_mm=float(np.linalg.norm(np.array(actual)-target)/scale*1000),
                final_current_grasp_distance_mm=float(np.linalg.norm(np.array(after['tip_pos'])-after['grasp_point'])/scale*1000),
                reached_commanded_target=recovery['returned']['log']['result']['reached'],
                holding_after=after['holding'], remaining_steps_after=after['steps_left'])
        rows.append(row)
    return rows


def analyze(out, proof_path):
    m = screen.verify(out); proof = verify_seal(read(proof_path))
    if (not proof['complete_accounting'] or not proof['comparison_valid']
            or proof['auditor_sha256'] != sha(screen.__file__) or proof['manifest_sha256'] != m['sha256']
            or proof['terminal_sha256'] != sha(out/'results.json') or len(proof['records']) != 24):
        raise ValueError('complete valid factorial audit required')
    for path, expected in proof['raw_inputs'].items():
        if sha(out/path) != expected: raise ValueError('raw execution evidence drift')
    records = []
    for r in proof['records']:
        directory = out/r['arm']/r['case']
        changes = endpoint_changes(read(directory/'public_trace.json'), r['repairs'], r['physical_recovery'],
                                   regrasp_enabled=m['proposals'][r['arm']]['regrasp_enabled'])
        if 'tracked' not in r['arm'] and any(c.get('target_changed') for c in changes):
            raise ValueError('unmodified control changed the endpoint')
        records.append({'arm': r['arm'], 'case': r['case'], 'success': r['qualified_success'],
                        'recoveries': changes, 'trace_sha256': sha(directory/'public_trace.json')})
    changed = [c for r in records for c in r['recoveries'] if c.get('target_changed')]
    return seal({'schema': 'contact-refresh-physical-target-effects-v1', 'script_sha256': sha(__file__),
        'primary_audit_sha256': sha(proof_path), 'records': records, 'changed_endpoint_calls': len(changed),
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Actual source and recovery action targets at recorded call boundaries. Later full completion remains the efficacy outcome; these are not matched single-site causal effects or learned applicability labels.'})


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True); p.add_argument('--proof', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True); a = p.parse_args()
    report = analyze(a.run.resolve(), a.proof.resolve()); write_new(a.out, report)
    print(json.dumps({'changed_endpoint_calls': report['changed_endpoint_calls']}), flush=True)
