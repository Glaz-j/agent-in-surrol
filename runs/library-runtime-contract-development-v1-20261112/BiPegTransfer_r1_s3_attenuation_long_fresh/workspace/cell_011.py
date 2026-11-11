def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if outcome.get('reached', False) or outcome.get('terminated', False) or outcome.get('truncated', False):
        return
    if args.get('gripper', 1.0) >= 0:
        return
    arm = args.get('arm', 0)
    if arm not in (0, 1) or arm >= robo.n_arms:
        return
    s = robo.state(arm)
    if s.success or s.terminated or s.truncated or not s.holding:
        return
    budget = min(3, 6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0:
        return
    target = args.get('xyz')
    start = outcome.get('start_xyz')
    if target is None or start is None or len(target) != 3 or len(start) != 3:
        return
    if outcome.get('steps_used', 0) < args.get('max_steps', 40):
        return
    if not outcome.get('angle_reached', True):
        return
    u = 0.01 * s.world_scale
    if u <= 0:
        return
    remaining = sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]) ** 0.5
    original = sum([(target[i] - start[i]) ** 2 for i in range(3)]) ** 0.5
    if not (0.02 * u < remaining <= 1.5 * u):
        return
    if original - remaining < 0.5 * u:
        return
    if abs(target[2] - s.tip_pos[2]) > 0.15 * u:
        return
    if s.tip_pos[2] <= s.desired_goal[2] + u:
        return
    clip = args.get('step_clip')
    if clip is None:
        clip = 0.4 * u
    clip = min(clip, 0.7 * u)
    if clip <= 0:
        return
    robo.move_to(list(target), gripper=-1.0, arm=arm,
                 step_clip=clip, tol=0.02 * u, max_steps=budget)
recover({'states': [{'step': 26, 'steps_left': 24, 'tip_pos': (2.59398, 0.01801, 3.72499), 'tip_euler': (-1.5708, 0.0, 1.22598), 'jaw_opening': 0.69813, 'object_pos': (2.58347, -0.03196, 3.67307), 'object_yaw': -1.84292, 'grasp_point': (2.59019, -0.00791, 3.68881), 'achieved_goal': (2.58347, -0.03196, 3.67307), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.16507, 'holding': False, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60672, 0.08905, 3.5405), 'arm': 0, 'n_arms': 2}, {'step': 26, 'steps_left': 24, 'tip_pos': (2.6007, -0.05008, 3.68802), 'tip_euler': (-1.5704, 0.00037, 2.3103), 'jaw_opening': 0.14766, 'object_pos': (2.58347, -0.03196, 3.67307), 'object_yaw': 2.34655, 'grasp_point': (2.60093, -0.04978, 3.68617), 'achieved_goal': (2.58347, -0.03196, 3.67307), 'desired_goal': (2.6, 0.065, 3.5405), 'goal_dist': 0.16507, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.60672, 0.08905, 3.5405), 'arm': 1, 'n_arms': 2}], 'event': {'name': 'move_to', 'arguments': {'arm': 1, 'xyz': [2.60072, -0.025, 3.6879999999999997], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.035, 'max_steps': 3}, 'outcome': {'arm': 1, 'target_xyz': [2.60072, -0.025, 3.6879999999999997], 'start_xyz': [2.6007113456726074, -0.15444916486740112, 3.68792462348938], 'final_xyz': [2.6006956100463867, -0.050081923604011536, 3.6880247592926025], 'final_dist': 0.025081947682942776, 'reached': False, 'steps_used': 3, 'max_steps': 3, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 2.310301909306999, 'angle_error': 0.0, 'angle_reached': True, 'step': 26}}, 'max_extra_steps': 6})