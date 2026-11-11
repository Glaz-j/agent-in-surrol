def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if outcome.get('reached', False) or outcome.get('terminated', False) or outcome.get('truncated', False):
        return
    if outcome.get('steps_used', 0) < outcome.get('max_steps', 1):
        return
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    if s.success or s.terminated or s.truncated or not s.holding:
        return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0 or args.get('gripper', 1) >= 0:
        return
    target = outcome.get('target_xyz')
    if target is None or len(target) != 3:
        return
    unit = 0.01 * s.world_scale
    clip = args.get('step_clip')
    if clip is None:
        clip = 0.4 * unit
    clip = min(clip, 0.4 * unit)
    if clip <= 0:
        return
    distance = sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]) ** 0.5
    goal_distance = sum([(target[i] - s.desired_goal[i]) ** 2 for i in range(3)]) ** 0.5
    if distance <= 0.02 * unit or distance > budget * clip or goal_distance > 0.5 * unit:
        return
    return robo.move_to(list(target), gripper=-1.0, arm=arm,
                        step_clip=clip, max_steps=budget)

recover({'states': [{'step': 39, 'steps_left': 11, 'tip_pos': (2.77135, 0.00135, 3.57599), 'tip_euler': (-1.57074, -0.00041, 0.18599), 'jaw_opening': 0.14882, 'object_pos': (2.80434, 0.0044, 3.56583), 'object_yaw': 0.09486, 'grasp_point': (2.77092, 0.00122, 3.57668), 'achieved_goal': (2.77092, 0.00122, 3.58018), 'desired_goal': (2.79903, 0.00135, 3.576), 'goal_dist': 0.02842, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.79903, 0.00135, 3.576), 'arm': 0, 'n_arms': 1}], 'event': {'name': 'move_to', 'arguments': {'arm': 0, 'xyz': [2.79903, 0.00135, 3.576], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.020000000000000004, 'max_steps': 5}, 'outcome': {'arm': 0, 'target_xyz': [2.79903, 0.00135, 3.576], 'start_xyz': [2.6720850467681885, -0.0368029959499836, 3.581960678100586], 'final_xyz': [2.771346092224121, 0.0013518445193767548, 3.5759921073913574], 'final_dist': 0.027683908962408084, 'reached': False, 'steps_used': 5, 'max_steps': 5, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 0.18598748195238823, 'angle_error': 0.0, 'angle_reached': True, 'step': 39}}, 'max_extra_steps': 6})