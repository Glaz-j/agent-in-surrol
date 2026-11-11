import math

def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    outcome = event.get('outcome', {})
    args = event.get('arguments', {})
    if outcome.get('reached', False) or outcome.get('terminated', False) or outcome.get('truncated', False):
        return
    if args.get('gripper', -1) <= 0:
        return
    arm = args.get('arm', 0)
    if arm not in (0, 1):
        return
    s = robo.state(arm=arm)
    if s.success or s.terminated or s.truncated or s.holding:
        return
    for other_arm in range(s.n_arms):
        other = robo.state(arm=other_arm)
        if other.success or other.terminated or other.truncated or other.holding:
            return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget < 1:
        return
    g = s.grasp_point
    target = args.get('xyz')
    if g is None or target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    if not all([math.isfinite(float(v)) for v in target]):
        return
    target_error = math.sqrt(sum([(target[i] - g[i]) ** 2 for i in range(3)]))
    lateral_error = math.hypot(s.tip_pos[0] - g[0], s.tip_pos[1] - g[1])
    height = s.tip_pos[2] - g[2]
    if target_error > 0.1 * u or lateral_error > 0.2 * u:
        return
    if height <= 0.02 * u or height > 1.2 * u or s.jaw_opening < 0.3:
        return
    result = robo.move_to(list(g), gripper=-1.0, arm=arm,
                          step_clip=0.5 * u, max_steps=budget)
    return {'reached': result.reached, 'steps_used': result.steps_used,
            'terminated': result.terminated, 'truncated': result.truncated}

recover({'states': [{'step': 11, 'steps_left': 39, 'tip_pos': (2.59398, 0.01801, 3.72499), 'tip_euler': (-1.57081, -1e-05, 1.22621), 'jaw_opening': 0.69813, 'object_pos': (2.58499, -0.135, 3.523), 'object_yaw': -1.93795, 'grasp_point': (2.59397, -0.11167, 3.53801), 'achieved_goal': (2.58499, -0.135, 3.523), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.20133, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60898, 0.08833, 3.5405), 'arm': 0, 'n_arms': 2}, {'step': 11, 'steps_left': 39, 'tip_pos': (2.60092, -0.15484, 3.58234), 'tip_euler': (-1.57169, 0.00333, 2.28182), 'jaw_opening': 0.65469, 'object_pos': (2.58499, -0.135, 3.523), 'object_yaw': 2.25084, 'grasp_point': (2.60071, -0.15444, 3.53801), 'achieved_goal': (2.58499, -0.135, 3.523), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.20133, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60898, 0.08833, 3.5405), 'arm': 1, 'n_arms': 2}], 'event': {'name': 'move_to', 'arguments': {'arm': 1, 'xyz': [2.60072, -0.15444, 3.538], 'gripper': 1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.025, 'max_steps': 6}, 'outcome': {'arm': 1, 'target_xyz': [2.60072, -0.15444, 3.538], 'start_xyz': [2.600712299346924, -0.15444935858249664, 3.6380012035369873], 'final_xyz': [2.600919723510742, -0.15483960509300232, 3.5823354721069336], 'final_dist': 0.0443377227725534, 'reached': False, 'steps_used': 6, 'max_steps': 6, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 2.281817404802724, 'angle_error': 0.0, 'angle_reached': True, 'step': 11}}, 'max_extra_steps': 6})