"""Complete-cohort continuation evidence with public relative geometry."""
import numpy as np

from repro.program_learning.artifacts import ROOT, read, sha, seal, verify_seal
from repro.program_learning.analysis import python_cells
from repro.recovery_joint_state.compact import logged
from repro.recovery_grasp_repair_v2.baseline import BODY, MONITOR
from scripts import run_grasp_repair_pilot_v2 as pilot
from scripts import audit_grasp_repair_runtime as strict
from .packing import pack, unpack

SOURCE = ROOT/'runs/recovery-grasp-repair-pilot-v2-20261116'
PROOF = ROOT/'results/recovery-grasp-repair-pilot-v2-20261116/final-audit.json'
FIXED = ROOT/'runs/recovery-gripper-fault-controls-v1-20261116'


def normalized(state):
    scale = state['world_scale']; anchor = np.asarray(state['grasp_point'], dtype=float)
    if not np.isfinite(scale) or scale <= 0 or anchor.shape != (3,): raise ValueError('valid physical state required')
    result = {k: state[k] for k in ('arm', 'n_arms', 'steps_left', 'holding', 'jaw_opening', 'terminated', 'truncated')}
    for name in ('tip_pos', 'object_pos', 'desired_goal', 'place_point'):
        result[name+'_minus_grasp_m'] = ((np.asarray(state[name])-anchor)/scale).tolist()
    result['tip_yaw_minus_object_yaw'] = float(state['tip_euler'][2]-state['object_yaw'])
    return result


def trajectory(directory):
    result = read(directory/'result.json'); trace = read(directory/'public_trace.json')
    motions = []
    for index, call in enumerate(trace):
        if call['name'] == 'view_env_state': continue
        if call['name'] == 'move_to_both':
            args = call['arguments']; returned = call['returned']['log']['result']; arms = []
            for side, key in ((0, 'first'), (1, 'second')):
                before = call['before'][side]; after = call['after'][side]; scale = before['world_scale']
                outcome = {k: returned[key][k] for k in ('reached', 'steps_used', 'max_steps', 'angle_reached', 'angle_error')}
                outcome['final_dist_m'] = returned[key]['final_dist']/scale
                arms.append({'arm': side, 'before': normalized(before), 'after': normalized(after), 'result': outcome,
                    'target_minus_grasp_m': ((np.asarray(args['xyz'+str(side)])-before['grasp_point'])/scale).tolist(),
                    'gripper': args['gripper'+str(side)], 'max_steps': args['max_steps'],
                    'step_clip_m': args['step_clip']/scale if args['step_clip'] is not None else None})
            motions.append({'public_trace_index': index, 'name': call['name'], 'simultaneous_arms': arms,
                            'physical_steps': call['after'][0]['step']-call['before'][0]['step']})
            continue
        if call['name'] not in ('move_to', 'set_gripper'): raise ValueError('unreviewed physical API in feedback')
        side = call['arguments']['arm']; before = call['before'][side]; after = call['after'][side]
        args = call['arguments']; values = {k: v for k, v in args.items() if k not in ('xyz', 'step_clip', 'tol', 'target_angle')}
        if call['name'] == 'move_to':
            values['target_minus_grasp_m'] = ((np.asarray(args['xyz'])-before['grasp_point'])/before['world_scale']).tolist()
            values['step_clip_m'] = args['step_clip']/before['world_scale'] if args['step_clip'] is not None else None
            values['tol_m'] = args['tol']/before['world_scale'] if args['tol'] is not None else None
            values['target_angle_minus_object_yaw'] = args['target_angle']-before['object_yaw'] if args['target_angle'] is not None else None
        returned = call['returned']['log']['result']
        outcome = {k: returned[k] for k in ('reached', 'steps_used', 'max_steps', 'angle_reached', 'angle_error', 'grasp_constraint', 'jaws_blocked') if k in returned}
        if 'final_dist' in returned: outcome['final_dist_m'] = returned['final_dist']/before['world_scale']
        motions.append({'public_trace_index': index, 'name': call['name'], 'arguments': values,
                        'before': normalized(before), 'after': normalized(after), 'result': outcome,
                        'physical_steps': after['step']-before['step']})
    return {'success': result['success'], 'steps': result['env_steps'], 'queries': result['public_state_queries'],
            'motions': motions, 'monitor_events': [{k: v for k, v in e.items() if k not in ('step', 'index')}
                                                   for e in logged(directory, 'MONITOR_EVENT')]}


def dataset():
    m = verify_seal(read(SOURCE/'manifest.json')); proof = verify_seal(read(PROOF))
    if (m['implementation'] != pilot.implementation() or not proof['complete_accounting']
            or not proof['comparison_valid'] or not proof['valid_program_execution']
            or proof['manifest_sha256'] != m['sha256'] or proof['auditor_sha256'] != sha(pilot.__file__)):
        raise ValueError('complete valid multistep pilot required')
    folder = PROOF.parent
    for name, key in (('base-audit.json', 'base_audit_sha256'), ('runtime-audit.json', 'runtime_audit_sha256')):
        if sha(folder/name) != proof[key]: raise ValueError('pilot proof drift')
    base = verify_seal(read(folder/'base-audit.json'))
    if base['native_audit_sha256'] != sha(folder/'native-audit.json'): raise ValueError('native proof drift')
    runtime = strict.audit(SOURCE, folder/'native-audit.json')
    if runtime != read(folder/'runtime-audit.json') or not runtime['valid_program_execution']:
        raise ValueError('rejected repair must not supply efficacy labels')
    pilot.pilot.prerequisite()
    sources = {str(pid): [c['code'] for c in python_cells(read(pilot.pilot.controls.SOURCE/'parents'/f'{pid}.json')['responses'])]
               for pid in sorted({c['program'] for c in m['cases']})}
    cases = []
    for c in m['cases']:
        cases.append({'program': c['program'], 'condition': 'fault' if c['parameters']['enabled'] else 'clean',
            'xy_endpoint_control': trajectory(FIXED/'xy'/c['id']),
            'regrasp_no_binding_update': trajectory(SOURCE/'regrasp'/c['id']),
            'regrasp_with_xy': trajectory(SOURCE/'regrasp_xy'/c['id'])})
    return seal({'schema': 'grasp-repair-continuation-feedback-v1', 'primary_audit_sha256': sha(PROOF),
        'implementation_sha256': sha(__file__), 'source_programs': sources,
        'baseline': {'body': BODY, 'monitor': MONITOR}, 'cases': cases,
        'costs': proof['costs'], 'scope': 'All six exposed development cases; relative public geometry; complete outcomes, not counterfactual labels for unexecuted proposals.'})


def payload(data, matched):
    packed = pack(data['cases']) if matched else []
    if matched and unpack(packed) != data['cases']: raise ValueError('feedback compression lost evidence')
    return {'source_programs': data['source_programs'], 'baseline': data['baseline'],
        'native_horizon': 50, 'repair_step_cap': 14, 'max_invocations': 2,
        'binding_policy': 'Fixed xy policy retained in all candidate screens.',
        'evaluation': 'Every candidate will be tested with its own monitor and the supplied fixed monitor on the full development cohort. Invalid attempts remain charged. New-source transfer is later.',
        'execution_feedback': packed,
        'objective': 'Improve final task completion after grasp acquisition or transfer disruption, preserving normal behavior and continuation budget. Handle actual public geometry and effects, not scene identity or host fault timing.'}
