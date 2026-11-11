import math

def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    outcome = event.get('outcome', {})
    if outcome.get('reached', True) or outcome.get('terminated', False) or outcome.get('truncated', False):
        return
    args = event.get('arguments', {})
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    if s.success or s.terminated or s.truncated or not s.holding or s.n_arms != 1:
        return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0 or args.get('gripper', 1) >= 0:
        return
    target = args.get('xyz')
    if target is None or len(target) != 3:
        return
    if not all([math.isfinite(v) for v in target]):
        return
    unit = 0.01 * s.world_scale
    residual = math.sqrt(sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]))
    goal_offset = math.sqrt(sum([(target[i] - s.desired_goal[i]) ** 2 for i in range(3)]))
    if residual <= 0.02 * unit or residual > 2.0 * unit or goal_offset > 0.1 * unit:
        return
    if s.place_point is not None:
        fixture_offset = math.sqrt(sum([(s.place_point[i] - s.desired_goal[i]) ** 2 for i in range(3)]))
        if fixture_offset > 0.02 * unit:
            return
    robo.move_to(list(target), gripper=-1.0, arm=arm, step_clip=0.4 * unit, max_steps=budget)

recover({'states': [{'step': 42, 'steps_left': 8, 'tip_pos': (2.77135, 0.00135, 3.57599), 'tip_euler': (-1.57074, -0.00041, 0.18598), 'jaw_opening': 0.14884, 'object_pos': (2.80436, 0.00439, 3.56585), 'object_yaw': 0.09466, 'grasp_point': (2.77092, 0.00122, 3.57668), 'achieved_goal': (2.77092, 0.00122, 3.58018), 'desired_goal': (2.79903, 0.00135, 3.576), 'goal_dist': 0.02841, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.79903, 0.00135, 3.576), 'arm': 0, 'n_arms': 1}], 'event': {'name': 'move_to', 'arguments': {'arm': 0, 'xyz': [2.79903, 0.00135, 3.576], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.020000000000000004, 'max_steps': 5}, 'outcome': {'arm': 0, 'target_xyz': [2.79903, 0.00135, 3.576], 'start_xyz': [2.6720850467681885, -0.03680301085114479, 3.581960678100586], 'final_xyz': [2.771346092224121, 0.001351818791590631, 3.5759921073913574], 'final_dist': 0.027683908960705852, 'reached': False, 'steps_used': 5, 'max_steps': 5, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 0.18597973991571182, 'angle_error': 0.0, 'angle_reached': True, 'step': 42}}, 'max_extra_steps': 6})