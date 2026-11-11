import math

def recover(ctx):
    s = robo.state()
    if robo.done or s.success or s.terminated or s.truncated:
        return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0 or s.holding or s.grasp_point is None:
        return
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    if args.get('arm', 0) != 0 or args.get('gripper', -1.0) <= 0:
        return
    outcome = event.get('outcome', {})
    if outcome.get('reached', False):
        return
    target = args.get('xyz')
    if target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    g = s.grasp_point
    p = s.tip_pos
    # Only complete a near-vertical grasp approach; do not replan transport.
    # Keep the correction close to the archived target so its fixed lift fits.
    if math.dist(target, g) > 0.08 * u:
        return
    if math.hypot(p[0] - g[0], p[1] - g[1]) > 0.2 * u:
        return
    if not 0.02 * u < p[2] - g[2] <= 1.2 * u:
        return
    yaw = s.object_yaw
    if yaw is not None:
        yaw = s.tip_euler[2] + (yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    try:
        robo.move_to(list(g), gripper=1.0, arm=0, target_yaw=yaw,
                     tol=0.02 * u, step_clip=0.4 * u, max_steps=budget)
    except BaseException:
        return

recover({'states': [{'step': 42, 'steps_left': 8, 'tip_pos': (2.77135, 0.00135, 3.57599), 'tip_euler': (-1.57074, -0.00041, 0.18598), 'jaw_opening': 0.14884, 'object_pos': (2.80436, 0.00439, 3.56585), 'object_yaw': 0.09466, 'grasp_point': (2.77092, 0.00122, 3.57668), 'achieved_goal': (2.77092, 0.00122, 3.58018), 'desired_goal': (2.79903, 0.00135, 3.576), 'goal_dist': 0.02841, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.79903, 0.00135, 3.576), 'arm': 0, 'n_arms': 1}], 'event': {'name': 'move_to', 'arguments': {'arm': 0, 'xyz': [2.79903, 0.00135, 3.576], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.020000000000000004, 'max_steps': 5}, 'outcome': {'arm': 0, 'target_xyz': [2.79903, 0.00135, 3.576], 'start_xyz': [2.6720850467681885, -0.03680301085114479, 3.581960678100586], 'final_xyz': [2.771346092224121, 0.001351818791590631, 3.5759921073913574], 'final_dist': 0.027683908960705852, 'reached': False, 'steps_used': 5, 'max_steps': 5, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 0.18597973991571182, 'angle_error': 0.0, 'angle_reached': True, 'step': 42}}, 'max_extra_steps': 6})