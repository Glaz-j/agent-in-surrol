import math

def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if outcome.get('reached', False) or outcome.get('terminated', False) or outcome.get('truncated', False):
        return
    if args.get('gripper', 1) >= 0 or args.get('target_angle') is not None:
        return
    if args.get('target_yaw') is not None or args.get('target_pitch') is not None:
        return
    allowed = int(ctx.get('max_extra_steps', 0))
    if allowed <= 0:
        return
    arm = args.get('arm', 0)
    if arm not in (0, 1):
        return
    first = robo.state(0)
    if first.success or first.terminated or first.truncated or arm >= first.n_arms:
        return
    s = robo.state(arm=arm)
    if s.success or s.terminated or s.truncated or not s.holding:
        return
    if outcome.get('step', s.step) != s.step:
        return
    budget = min(6, allowed, s.steps_left - 2)
    if budget < 1:
        return
    for other_arm in range(s.n_arms):
        other = robo.state(arm=other_arm)
        if other.success or other.terminated or other.truncated:
            return
        if other_arm != arm and other.holding:
            return
    target = args.get('xyz')
    start = outcome.get('start_xyz')
    final = outcome.get('final_xyz')
    if target is None or start is None or final is None:
        return
    if len(target) != 3 or len(start) != 3 or len(final) != 3:
        return
    values = list(target) + list(start) + list(final)
    if not all([math.isfinite(float(v)) for v in values]):
        return
    if outcome.get('steps_used', 0) < args.get('max_steps', 40):
        return
    u = 0.01 * s.world_scale
    clip = args.get('step_clip')
    if clip is None:
        clip = 0.4 * u
    if not math.isfinite(clip) or clip <= 0:
        return
    clip = min(clip, 0.7 * u)
    tol = args.get('tol')
    if tol is None:
        tol = 0.02 * u
    if not math.isfinite(tol) or tol <= 0:
        return
    residual = math.sqrt(sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]))
    original = math.sqrt(sum([(target[i] - start[i]) ** 2 for i in range(3)]))
    progress = math.sqrt(sum([(final[i] - start[i]) ** 2 for i in range(3)]))
    if residual <= tol or residual > 1.5 * u:
        return
    if progress < 0.25 * u or original - residual < 0.25 * u:
        return
    if abs(target[2] - start[2]) > 0.1 * u or abs(target[2] - s.tip_pos[2]) > 0.1 * u:
        return
    needed = int(math.ceil(residual / clip)) + 1
    if needed > budget:
        return
    result = robo.move_to(list(target), gripper=-1.0, arm=arm,
                          step_clip=clip, tol=tol, max_steps=needed)
    return {'reached': result.reached, 'steps_used': result.steps_used,
            'terminated': result.terminated, 'truncated': result.truncated}

recover({'states': [{'step': 25, 'steps_left': 25, 'tip_pos': (2.59398, 0.01801, 3.72499), 'tip_euler': (-1.5708, 0.0, 1.226), 'jaw_opening': 0.69813, 'object_pos': (2.57926, -0.03331, 3.67449), 'object_yaw': -1.74571, 'grasp_point': (2.58361, -0.00873, 3.69003), 'achieved_goal': (2.57926, -0.03331, 3.67449), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.16748, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60435, 0.08958, 3.5405), 'arm': 0, 'n_arms': 2}, {'step': 25, 'steps_left': 25, 'tip_pos': (2.60072, -0.05015, 3.68799), 'tip_euler': (-1.57089, 8e-05, 2.31374), 'jaw_opening': 0.18251, 'object_pos': (2.57926, -0.03331, 3.67449), 'object_yaw': 2.44185, 'grasp_point': (2.59825, -0.04933, 3.68653), 'achieved_goal': (2.57926, -0.03331, 3.67449), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.16748, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60435, 0.08958, 3.5405), 'arm': 1, 'n_arms': 2}], 'event': {'name': 'move_to', 'arguments': {'arm': 1, 'xyz': [2.60072, -0.025, 3.6879999999999997], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.035, 'max_steps': 3}, 'outcome': {'arm': 1, 'target_xyz': [2.60072, -0.025, 3.6879999999999997], 'start_xyz': [2.600722074508667, -0.1544366031885147, 3.6879162788391113], 'final_xyz': [2.600722074508667, -0.050154998898506165, 3.6879944801330566], 'final_dist': 0.025154999589671306, 'reached': False, 'steps_used': 3, 'max_steps': 3, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 2.3137382639638275, 'angle_error': 0.0, 'angle_reached': True, 'step': 25}}, 'max_extra_steps': 6})