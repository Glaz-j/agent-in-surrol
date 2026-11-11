def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if outcome.get('reached', True) or outcome.get('terminated', False) or outcome.get('truncated', False):
        return
    if args.get('gripper', -1) <= 0:
        return
    arm = args.get('arm', 0)
    if arm not in (0, 1) or arm >= robo.n_arms:
        return
    s = robo.state(arm=arm)
    if s.success or s.terminated or s.truncated or s.holding:
        return
    allowance = min(6, max(0, int(ctx.get('max_extra_steps', 0))))
    budget = min(max(0, allowance - 2), max(0, s.steps_left - 2))
    if budget == 0 or s.grasp_point is None:
        return
    for other in range(s.n_arms):
        other_state = robo.state(arm=other)
        if other_state.success or other_state.terminated or other_state.truncated or other_state.holding:
            return
    target = args.get('xyz')
    if target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    grasp = s.grasp_point
    tip = s.tip_pos
    target_error = sum([(target[i] - grasp[i]) ** 2 for i in range(3)])
    lateral_error = sum([(tip[i] - target[i]) ** 2 for i in range(2)])
    residual = sum([(tip[i] - target[i]) ** 2 for i in range(3)])
    if target_error > (0.04 * u) ** 2:
        return
    if lateral_error > (0.08 * u) ** 2:
        return
    if tip[2] <= target[2] or residual <= (0.02 * u) ** 2 or residual > (0.4 * u) ** 2:
        return
    if s.jaw_opening < 0.5:
        return
    return robo.move_to(list(target), gripper=1.0, arm=arm,
                        step_clip=0.3 * u, max_steps=budget)

recover({'states': [{'step': 10, 'steps_left': 40, 'tip_pos': (2.59398, 0.01801, 3.72499), 'tip_euler': (-1.57081, -1e-05, 1.22623), 'jaw_opening': 0.69813, 'object_pos': (2.585, -0.135, 3.523), 'object_yaw': -1.93802, 'grasp_point': (2.59397, -0.11167, 3.53801), 'achieved_goal': (2.585, -0.135, 3.523), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.20132, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60897, 0.08833, 3.5405), 'arm': 0, 'n_arms': 2}, {'step': 10, 'steps_left': 40, 'tip_pos': (2.60081, -0.1546, 3.54709), 'tip_euler': (-1.57175, 0.00351, 2.27054), 'jaw_opening': 0.6516, 'object_pos': (2.585, -0.135, 3.523), 'object_yaw': 2.25077, 'grasp_point': (2.60071, -0.15444, 3.53801), 'achieved_goal': (2.585, -0.135, 3.523), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.20132, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60897, 0.08833, 3.5405), 'arm': 1, 'n_arms': 2}], 'event': {'name': 'move_to', 'arguments': {'arm': 1, 'xyz': [2.60072, -0.15444, 3.538], 'gripper': 1.0, 'target_angle': 2.25061, 'tol': None, 'step_clip': 0.025, 'max_steps': 5}, 'outcome': {'arm': 1, 'target_xyz': [2.60072, -0.15444, 3.538], 'start_xyz': [2.6007118225097656, -0.1544492095708847, 3.618053674697876], 'final_xyz': [2.6008148193359375, -0.15460488200187683, 3.547086238861084], 'final_dist': 0.009088229388703102, 'reached': False, 'steps_used': 5, 'max_steps': 5, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 2.2705422746446935, 'angle_error': -0.019932274644693493, 'angle_reached': True, 'step': 10}}, 'max_extra_steps': 6})