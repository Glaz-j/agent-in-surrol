import math

def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    outcome = event.get('outcome', {})
    arguments = event.get('arguments', {})
    if outcome.get('reached', True) or outcome.get('terminated', False) or outcome.get('truncated', False):
        return
    if outcome.get('steps_used', 0) < outcome.get('max_steps', 1):
        return
    arm = arguments.get('arm', 0)
    if arm not in (0, 1):
        return
    s = robo.state(arm=arm)
    if s.success or s.terminated or s.truncated or not s.holding:
        return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0 or arguments.get('gripper', 1) >= 0:
        return
    target = arguments.get('xyz')
    if target is None or len(target) != 3:
        return
    target = [float(v) for v in target]
    if not all([math.isfinite(v) for v in target]):
        return
    u = 0.01 * s.world_scale
    delta = [target[i] - s.tip_pos[i] for i in range(3)]
    distance = math.sqrt(sum([v * v for v in delta]))
    tol = arguments.get('tol')
    if tol is None:
        tol = 0.02 * u
    if distance <= tol or distance > 2 * u or abs(delta[2]) > 0.2 * u:
        return
    speed = arguments.get('step_clip')
    if speed is None:
        speed = 0.4 * u
    speed = min(float(speed), 0.7 * u)
    if not math.isfinite(speed) or speed <= 0:
        return
    required = int(math.ceil(distance / speed)) + 1
    if required > budget:
        return
    return robo.move_to(target, gripper=-1, arm=arm, tol=tol, step_clip=speed, max_steps=required)

recover({'states': [{'step': 20, 'steps_left': 30, 'tip_pos': (2.62398, 0.01801, 3.72499), 'tip_euler': (-1.5708, 1e-05, 1.22615), 'jaw_opening': 0.69813, 'object_pos': (2.61572, -0.02855, 3.67347), 'object_yaw': -1.97515, 'grasp_point': (2.62552, -0.00568, 3.69068), 'achieved_goal': (2.61572, -0.02855, 3.67347), 'desired_goal': (2.63, 0.065, 3.5405), 'goal_dist': 0.16321, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.6398, 0.08787, 3.5405), 'arm': 0, 'n_arms': 2}, {'step': 20, 'steps_left': 30, 'tip_pos': (2.6307, -0.05014, 3.688), 'tip_euler': (-1.57044, 0.00016, 2.26326), 'jaw_opening': 0.12, 'object_pos': (2.61572, -0.02855, 3.67347), 'object_yaw': 2.21913, 'grasp_point': (2.63073, -0.04838, 3.68574), 'achieved_goal': (2.61572, -0.02855, 3.67347), 'desired_goal': (2.63, 0.065, 3.5405), 'goal_dist': 0.16321, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.6398, 0.08787, 3.5405), 'arm': 1, 'n_arms': 2}], 'event': {'name': 'move_to', 'arguments': {'arm': 1, 'xyz': [2.63072, -0.025, 3.6879999999999997], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.035, 'max_steps': 3}, 'outcome': {'arm': 1, 'target_xyz': [2.63072, -0.025, 3.6879999999999997], 'start_xyz': [2.6307144165039062, -0.1544398069381714, 3.687922716140747], 'final_xyz': [2.6307036876678467, -0.05014150217175484, 3.687995195388794], 'final_dist': 0.025141507922732523, 'reached': False, 'steps_used': 3, 'max_steps': 3, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 2.263259332391786, 'angle_error': 0.0, 'angle_reached': True, 'step': 20}}, 'max_extra_steps': 6})