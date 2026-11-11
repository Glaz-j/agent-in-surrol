def recover(ctx):
    s0 = robo.state()
    if robo.done or s0.success or s0.terminated or s0.truncated:
        return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s0.steps_left - 2)
    if budget <= 0:
        return
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if outcome.get('reached', True):
        return
    arm = args.get('arm', 0)
    if arm not in range(s0.n_arms):
        return
    s = robo.state(arm=arm)
    if s.holding or s.success or s.terminated or s.truncated:
        return
    if args.get('gripper', -1.0) <= 0 or s.jaw_opening < 0.4:
        return
    g = s.grasp_point
    target = args.get('xyz')
    if g is None or target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    target_error = sum([(target[i] - g[i]) ** 2 for i in range(3)]) ** 0.5
    lateral_error = sum([(s.tip_pos[i] - g[i]) ** 2 for i in range(2)]) ** 0.5
    height = s.tip_pos[2] - g[2]
    if target_error > 0.2 * u or lateral_error > 0.2 * u:
        return
    if height <= 0.02 * u or height > 1.5 * u:
        return
    # Finish the interrupted vertical approach; do not close, lift, or transfer.
    # One bounded call accounts for the entire recovery step allowance.
    try:
        robo.move_to(list(g), gripper=1.0, arm=arm,
                     tol=0.02 * u, step_clip=0.8 * u,
                     max_steps=budget)
    except (RuntimeError, ValueError):
        return

recover({'states': [{'step': 11, 'steps_left': 39, 'tip_pos': (2.59398, 0.01801, 3.72499), 'tip_euler': (-1.57081, -1e-05, 1.22621), 'jaw_opening': 0.69813, 'object_pos': (2.58499, -0.135, 3.523), 'object_yaw': -1.93798, 'grasp_point': (2.59397, -0.11167, 3.53801), 'achieved_goal': (2.58499, -0.135, 3.523), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.20133, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60898, 0.08833, 3.5405), 'arm': 0, 'n_arms': 2}, {'step': 11, 'steps_left': 39, 'tip_pos': (2.60081, -0.1546, 3.55115), 'tip_euler': (-1.57175, 0.00351, 2.26931), 'jaw_opening': 0.65144, 'object_pos': (2.58499, -0.135, 3.523), 'object_yaw': 2.25081, 'grasp_point': (2.60071, -0.15444, 3.53801), 'achieved_goal': (2.58499, -0.135, 3.523), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.20133, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60898, 0.08833, 3.5405), 'arm': 1, 'n_arms': 2}], 'event': {'name': 'move_to', 'arguments': {'arm': 1, 'xyz': [2.60072, -0.15444, 3.538], 'gripper': 1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.025, 'max_steps': 6}, 'outcome': {'arm': 1, 'target_xyz': [2.60072, -0.15444, 3.538], 'start_xyz': [2.600712299346924, -0.15444935858249664, 3.6380012035369873], 'final_xyz': [2.6008145809173584, -0.15460218489170074, 3.5511465072631836], 'final_dist': 0.013147847835671368, 'reached': False, 'steps_used': 6, 'max_steps': 6, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 2.2693079912247325, 'angle_error': 0.0, 'angle_reached': True, 'step': 11}}, 'max_extra_steps': 6})