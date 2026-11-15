"""Expose endpoint-success versus grasp-state failures from settled controls."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.recovery_joint_state.compact import logged
from scripts import run_gripper_fault_controls as study


def analyze(out, proof_path):
    m = study.verify(out); proof = verify_seal(read(proof_path))
    if not (proof['complete_accounting'] and proof['comparison_valid']
            and proof['manifest_sha256'] == m['sha256']
            and proof['auditor_sha256'] == sha(study.__file__)
            and proof['terminal_sha256'] == sha(out/'results.json')):
        raise ValueError('complete valid controls required')
    for p, h in proof['raw_inputs'].items():
        if sha(out/p) != h: raise ValueError('controlled native evidence drift')
    rows = []
    for arm in m['arms']:
        for c in m['cases']:
            directory = out/arm/c['id']; result = read(directory/'result.json')
            trace = read(directory/'public_trace.json'); monitors = logged(directory, 'MONITOR_EVENT')
            endpoints = []
            for index, call in enumerate(trace):
                if call['name'] != 'move_to': continue
                args = call['arguments']; side = args['arm']; state = call['after'][side]
                returned = call['returned']['log']['result']
                gap = (args['xyz'][2]-state['grasp_point'][2])/state['world_scale']
                endpoints.append({'trace_index': index, 'arm': side,
                    'start_step': call['before'][side]['step'], 'end_step': state['step'],
                    'reached': returned['reached'], 'closed_command': args['gripper'] < 0,
                    'holding_before': call['before'][side]['holding'], 'holding_after': state['holding'],
                    'target_height_above_grasp_m': gap, 'steps_left': state['steps_left'],
                    'closed_reached_without_attachment': bool(args['gripper'] < 0 and returned['reached'] and not state['holding']),
                    'elevated_missing_attachment': bool(args['gripper'] < 0 and not state['holding'] and gap > .008)})
            rows.append({'arm': arm, 'case': c['id'], 'fault_enabled': c['parameters']['enabled'],
                'success': result['success'], 'steps': result['env_steps'], 'queries': result['public_state_queries'],
                'endpoints': endpoints, 'monitor_events': monitors,
                'repair_invocations': sum(e['repaired'] for e in monitors),
                'repair_steps': sum(e['repair_steps'] for e in monitors),
                'elevated_missing_attachment_endpoints': sum(e['elevated_missing_attachment'] for e in endpoints)})
    same_actions = [{'case': c['id'], 'same_actions': sha(out/'none'/c['id']/'actions.json') == sha(out/'xy'/c['id']/'actions.json')}
                    for c in m['cases']]
    return seal({'schema': 'gripper-control-endpoint-diagnostic-v1',
        'implementation_sha256': sha(__file__), 'primary_audit_sha256': sha(proof_path),
        'manifest_sha256': m['sha256'], 'rows': rows, 'paired_actions': same_actions,
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Descriptive complete-cohort endpoint/holding evidence; an 8 mm height diagnostic is not a proof of task phase or learned applicability. Source identity and clocks are provenance, not permitted generated-policy inputs.'})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True); p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True); a = p.parse_args()
    result = analyze(a.root.resolve(), a.audit.resolve()); write_new(a.out, result)
    print(json.dumps([{k: r[k] for k in ('arm', 'case', 'success', 'repair_invocations', 'repair_steps', 'elevated_missing_attachment_endpoints')}
                      for r in result['rows']]), flush=True)


if __name__ == '__main__': main()
