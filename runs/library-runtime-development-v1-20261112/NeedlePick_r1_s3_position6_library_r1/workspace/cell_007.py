import math

def recover(ctx):
    s = robo.state()
    if robo.done or s.success or s.terminated or s.truncated:
        return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0:
        return
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    arm = args.get('arm', 0)
    if arm != 0 or outcome.get('reached', False):
        return
    if args.get('gripper', -1.0) <= 0:
        return
    s = robo.state(arm=arm)
    if s.holding or s.success or s.terminated or s.truncated:
        return
    g = s.grasp_point
    target = args.get('xyz')
    if g is None or target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    # Only repair a final grasp descent; do not redirect a transport or hover.
    if math.dist(target, g) > 0.12 * u:
        return
    lateral = math.hypot(s.tip_pos[0] - g[0], s.tip_pos[1] - g[1])
    height = s.tip_pos[2] - g[2]
    if lateral > 0.15 * u or height <= 0.02 * u or height > 1.2 * u:
        return
    if s.jaw_opening < 0.5 or s.object_yaw is None:
        return
    # Equivalent jaw orientations differ by pi. Avoid a new rotation maneuver.
    delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    if abs(delta) > 0.15:
        return
    budget = min(budget, s.steps_left - 2)
    if budget <= 0:
        return
    robo.move_to(list(g), gripper=1.0, arm=arm,
                 target_yaw=s.tip_euler[2] + delta,
                 tol=0.02 * u, step_clip=0.5 * u, max_steps=budget)

recover({'states': [{'step': 35, 'steps_left': 15, 'tip_pos': (2.80134, 0.00135, 3.57599), 'tip_euler': (-1.57073, -0.00066, 0.19236), 'jaw_opening': 0.14598, 'object_pos': (2.83556, 0.00518, 3.56776), 'object_yaw': 0.14203, 'grasp_point': (2.80127, 0.00028, 3.57579), 'achieved_goal': (2.80127, 0.00028, 3.57929), 'desired_goal': (2.82903, 0.00135, 3.576), 'goal_dist': 0.02798, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.82903, 0.00135, 3.576), 'arm': 0, 'n_arms': 1}], 'event': {'name': 'move_to', 'arguments': {'arm': 0, 'xyz': [2.82903, 0.00135, 3.576], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.020000000000000004, 'max_steps': 5}, 'outcome': {'arm': 0, 'target_xyz': [2.82903, 0.00135, 3.576], 'start_xyz': [2.7020833492279053, -0.036802250891923904, 3.581960678100586], 'final_xyz': [2.8013391494750977, 0.0013538411585614085, 3.5759918689727783], 'final_dist': 0.027690851985097596, 'reached': False, 'steps_used': 5, 'max_steps': 5, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 0.1923617546822417, 'angle_error': 0.0, 'angle_reached': True, 'step': 35}}, 'max_extra_steps': 6})