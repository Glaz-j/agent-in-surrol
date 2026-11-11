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

recover({'states': [{'step': 26, 'steps_left': 24, 'tip_pos': (2.59398, 0.01801, 3.72499), 'tip_euler': (-1.5708, 0.0, 1.22598), 'jaw_opening': 0.69813, 'object_pos': (2.58316, -0.03197, 3.67192), 'object_yaw': -1.86355, 'grasp_point': (2.59037, -0.00806, 3.68715), 'achieved_goal': (2.58316, -0.03197, 3.67192), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.16419, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60721, 0.08891, 3.5405), 'arm': 0, 'n_arms': 2}, {'step': 26, 'steps_left': 24, 'tip_pos': (2.60071, -0.05014, 3.68801), 'tip_euler': (-1.57075, 0.00022, 2.31028), 'jaw_opening': 0.14534, 'object_pos': (2.58316, -0.03197, 3.67192), 'object_yaw': 2.32429, 'grasp_point': (2.60021, -0.05018, 3.68497), 'achieved_goal': (2.58316, -0.03197, 3.67192), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.16419, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60721, 0.08891, 3.5405), 'arm': 1, 'n_arms': 2}], 'event': {'name': 'move_to', 'arguments': {'arm': 1, 'xyz': [2.60072, -0.025, 3.6879999999999997], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.035, 'max_steps': 3}, 'outcome': {'arm': 1, 'target_xyz': [2.60072, -0.025, 3.6879999999999997], 'start_xyz': [2.600724935531616, -0.154442697763443, 3.68792462348938], 'final_xyz': [2.6007137298583984, -0.05014195293188095, 3.6880059242248535], 'final_dist': 0.025141954411700633, 'reached': False, 'steps_used': 3, 'max_steps': 3, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 2.3102752283522463, 'angle_error': 0.0, 'angle_reached': True, 'step': 26}}, 'max_extra_steps': 6})