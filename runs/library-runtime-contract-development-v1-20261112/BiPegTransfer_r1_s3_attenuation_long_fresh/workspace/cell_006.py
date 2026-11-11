def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    outcome = event.get('outcome', {})
    if outcome.get('reached', False) or outcome.get('terminated', False) or outcome.get('truncated', False):
        return
    args = event.get('arguments', {})
    if args.get('gripper', -1) <= 0:
        return
    arm = args.get('arm', 0)
    if arm not in (0, 1) or arm >= robo.n_arms:
        return
    s = robo.state(arm)
    if s.success or s.terminated or s.truncated or s.holding:
        return
    allowance = int(ctx.get('max_extra_steps', 0))
    budget = min(4, allowance, s.steps_left - 2)
    if budget <= 0:
        return
    g = s.grasp_point
    target = args.get('xyz')
    if g is None or target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    if u <= 0:
        return
    target_error = sum([(target[i] - g[i]) ** 2 for i in range(3)]) ** 0.5
    lateral_error = sum([(s.tip_pos[i] - g[i]) ** 2 for i in range(2)]) ** 0.5
    height = s.tip_pos[2] - g[2]
    if target_error > 0.08 * u or lateral_error > 0.08 * u:
        return
    if height <= 0.02 * u or height > 0.35 * u:
        return
    if s.jaw_opening < 0.4:
        return
    if outcome.get('rot_kind') != 'yaw' or s.object_yaw is None:
        return
    pi = 3.141592653589793
    yaw_error = (s.tip_euler[2] - s.object_yaw + pi / 2) % pi - pi / 2
    if abs(yaw_error) > 0.15:
        return
    robo.move_to(list(target), gripper=-1.0, arm=arm,
                 step_clip=0.3 * u, tol=0.02 * u, max_steps=budget)

recover({'states': [{'step': 11, 'steps_left': 39, 'tip_pos': (2.59398, 0.01801, 3.72499), 'tip_euler': (-1.57081, -1e-05, 1.22621), 'jaw_opening': 0.69813, 'object_pos': (2.58499, -0.135, 3.523), 'object_yaw': -1.93798, 'grasp_point': (2.59397, -0.11167, 3.53801), 'achieved_goal': (2.58499, -0.135, 3.523), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.20133, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60898, 0.08833, 3.5405), 'arm': 0, 'n_arms': 2}, {'step': 11, 'steps_left': 39, 'tip_pos': (2.60081, -0.1546, 3.55115), 'tip_euler': (-1.57175, 0.00351, 2.26931), 'jaw_opening': 0.65144, 'object_pos': (2.58499, -0.135, 3.523), 'object_yaw': 2.25081, 'grasp_point': (2.60071, -0.15444, 3.53801), 'achieved_goal': (2.58499, -0.135, 3.523), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.20133, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60898, 0.08833, 3.5405), 'arm': 1, 'n_arms': 2}], 'event': {'name': 'move_to', 'arguments': {'arm': 1, 'xyz': [2.60072, -0.15444, 3.538], 'gripper': 1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.025, 'max_steps': 6}, 'outcome': {'arm': 1, 'target_xyz': [2.60072, -0.15444, 3.538], 'start_xyz': [2.600712299346924, -0.15444935858249664, 3.6380012035369873], 'final_xyz': [2.6008145809173584, -0.15460218489170074, 3.5511465072631836], 'final_dist': 0.013147847835671368, 'reached': False, 'steps_used': 6, 'max_steps': 6, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 2.2693079912247325, 'angle_error': 0.0, 'angle_reached': True, 'step': 11}}, 'max_extra_steps': 6})