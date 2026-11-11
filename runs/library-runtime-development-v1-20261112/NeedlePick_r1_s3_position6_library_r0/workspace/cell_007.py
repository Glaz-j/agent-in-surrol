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

recover({'states': [{'step': 35, 'steps_left': 15, 'tip_pos': (2.80134, 0.00135, 3.57599), 'tip_euler': (-1.57073, -0.00066, 0.19236), 'jaw_opening': 0.14598, 'object_pos': (2.83556, 0.00518, 3.56776), 'object_yaw': 0.14203, 'grasp_point': (2.80127, 0.00028, 3.57579), 'achieved_goal': (2.80127, 0.00028, 3.57929), 'desired_goal': (2.82903, 0.00135, 3.576), 'goal_dist': 0.02798, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.82903, 0.00135, 3.576), 'arm': 0, 'n_arms': 1}], 'event': {'name': 'move_to', 'arguments': {'arm': 0, 'xyz': [2.82903, 0.00135, 3.576], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.020000000000000004, 'max_steps': 5}, 'outcome': {'arm': 0, 'target_xyz': [2.82903, 0.00135, 3.576], 'start_xyz': [2.7020833492279053, -0.036802250891923904, 3.581960678100586], 'final_xyz': [2.8013391494750977, 0.0013538411585614085, 3.5759918689727783], 'final_dist': 0.027690851985097596, 'reached': False, 'steps_used': 5, 'max_steps': 5, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 0.1923617546822417, 'angle_error': 0.0, 'angle_reached': True, 'step': 35}}, 'max_extra_steps': 6})