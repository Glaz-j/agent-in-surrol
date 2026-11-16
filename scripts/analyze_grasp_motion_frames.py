"""Audit moving grasp frames and target tolerances in every comparator move."""
import argparse
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new


def motion(call):
    args = call['arguments']; arm = args['arm']
    before, after = call['before'][arm], call['after'][arm]
    result = call['returned']['log']['result']; scale = before['world_scale']
    if scale <= 0 or scale != after['world_scale']: raise ValueError('invalid world scale')
    def delta(a, b): return [(x-y)/scale for x, y in zip(a, b)]
    target = args['xyz']; tip = after['tip_pos']; grasp = after['grasp_point']
    old_target = delta(target, before['grasp_point']); drift = delta(grasp, before['grasp_point'])
    live_target = delta(target, grasp)
    if any(abs(a-b-c) > 1e-12 for a, b, c in zip(old_target, drift, live_target)):
        raise ValueError('temporal frame identity failed')
    return {'arm': arm, 'start_step': before['step'], 'end_step': after['step'],
        'gripper': args['gripper'], 'cap': args['max_steps'],
        'explicit_tol_m': args['tol']/scale if args['tol'] is not None else None,
        'target_minus_grasp_before_m': old_target, 'grasp_displacement_m': drift,
        'target_minus_grasp_after_m': live_target,
        'tip_minus_grasp_after_m': delta(tip, grasp),
        'tip_to_live_grasp_m': math.dist(tip, grasp)/scale,
        'reported_target_error_m': result['final_dist']/scale,
        'reached_command_target': result['reached'], 'angle_error': result.get('angle_error'),
        'holding_after': after['holding']}


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    root = ROOT/'runs/recovery-grasp-repair-pilot-v2-20261116'
    folder = ROOT/'results/recovery-grasp-repair-pilot-v2-20261116'
    final = verify_seal(read(folder/'final-audit.json')); base = verify_seal(read(folder/'base-audit.json'))
    native = verify_seal(read(folder/'native-audit.json'))
    if (not final['comparison_valid'] or not final['valid_program_execution']
            or final['base_audit_sha256'] != sha(folder/'base-audit.json')
            or base['native_audit_sha256'] != sha(folder/'native-audit.json')
            or not native['comparison_valid']):
        raise ValueError('complete valid comparator evidence required')
    for name, h in native['raw_inputs'].items():
        if sha(root/name) != h: raise ValueError('native evidence drift')
    cases = []
    for case in read(root/'manifest.json')['cases']:
        directory = root/'regrasp_xy'/case['id']
        calls = read(directory/'public_trace.json'); result = read(directory/'result.json')
        rows = [dict(trace_index=i, **motion(call)) for i, call in enumerate(calls) if call['name'] == 'move_to']
        cases.append({'case': case['id'], 'success': result['success'], 'moves': rows,
                      'trace_sha256': sha(directory/'public_trace.json')})
    report = seal({'schema': 'grasp-motion-frame-diagnostic-v1', 'script_sha256': sha(__file__),
        'source_final_audit_sha256': sha(folder/'final-audit.json'),
        'source_native_audit_sha256': sha(folder/'native-audit.json'), 'cases': cases,
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'All six regrasp_xy cases, every single-arm move. Descriptive temporal geometry; no causal claim that a tolerance or budget edit would repair the task.'})
    write_new(args.out, report)
    print({'cases': len(cases), 'moves': sum(len(c['moves']) for c in cases)})


if __name__ == '__main__': main()
