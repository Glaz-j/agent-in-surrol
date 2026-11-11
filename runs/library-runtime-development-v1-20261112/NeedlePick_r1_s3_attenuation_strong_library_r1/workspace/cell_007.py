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

recover({'states': [{'step': 39, 'steps_left': 11, 'tip_pos': (2.77135, 0.00135, 3.57599), 'tip_euler': (-1.57074, -0.00041, 0.18599), 'jaw_opening': 0.14882, 'object_pos': (2.80434, 0.0044, 3.56583), 'object_yaw': 0.09486, 'grasp_point': (2.77092, 0.00122, 3.57668), 'achieved_goal': (2.77092, 0.00122, 3.58018), 'desired_goal': (2.79903, 0.00135, 3.576), 'goal_dist': 0.02842, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.79903, 0.00135, 3.576), 'arm': 0, 'n_arms': 1}], 'event': {'name': 'move_to', 'arguments': {'arm': 0, 'xyz': [2.79903, 0.00135, 3.576], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.020000000000000004, 'max_steps': 5}, 'outcome': {'arm': 0, 'target_xyz': [2.79903, 0.00135, 3.576], 'start_xyz': [2.6720850467681885, -0.0368029959499836, 3.581960678100586], 'final_xyz': [2.771346092224121, 0.0013518445193767548, 3.5759921073913574], 'final_dist': 0.027683908962408084, 'reached': False, 'steps_used': 5, 'max_steps': 5, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 0.18598748195238823, 'angle_error': 0.0, 'angle_reached': True, 'step': 39}}, 'max_extra_steps': 6})