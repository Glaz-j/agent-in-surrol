"""Two-by-two mechanism screen; these are hand-written comparators."""
from repro.recovery_grasp_tolerance.baseline import BODY, MONITOR
from repro.recovery_grasp_repair.baseline import GUARD, MISSING_GRASP

ARMS = ('endpoint', 'tracked_endpoint', 'regrasp', 'regrasp_tracked_endpoint')
OLD = '''elif not result.reached:
    result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=min(6, int(budget)))'''
NEW = '''elif not result.reached:
    endpoint = target
    if gripper > 0 and not state.holding and previous.arm == arm and float(target[2]) < float(result.start_xyz[2]) and float(np.linalg.norm(np.array(target, dtype=float)-np.array(previous.grasp_point, dtype=float))) <= 0.01*state.world_scale:
        endpoint = np.array(state.grasp_point, dtype=float)
    result = robo.move_to(endpoint, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=min(6, int(budget)))'''


def proposal(name):
    if name not in ARMS: raise ValueError('unknown frozen comparator')
    if BODY.count(OLD) != 1 or BODY.count('missing = '+MISSING_GRASP) != 1:
        raise ValueError('fixed baseline changed')
    body = BODY
    regrasp = name.startswith('regrasp')
    if not regrasp: body = body.replace('missing = '+MISSING_GRASP, 'missing = False')
    if 'tracked' in name: body = body.replace(OLD, NEW)
    return {'body': body, 'monitor': MONITOR if regrasp else '('+GUARD+') and not result.reached',
            'regrasp_enabled': regrasp, 'contact_refresh_enabled': 'tracked' in name}
