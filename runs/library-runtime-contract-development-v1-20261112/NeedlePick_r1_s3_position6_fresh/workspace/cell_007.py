import math

def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    outcome = event.get('outcome', {})
    if outcome.get('reached', False) or outcome.get('terminated', False) or outcome.get('truncated', False):
        return
    args = event.get('arguments', {})
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    if s.success or s.terminated or s.truncated or not s.holding:
        return
    budget = min(4, int(ctx.get('max_extra_steps', 0)), int(s.steps_left) - 2)
    if budget <= 0 or args.get('gripper', 1) >= 0:
        return
    target = args.get('xyz')
    if target is None or len(target) != 3:
        return
    target = [float(v) for v in target]
    if not all([math.isfinite(v) for v in target]):
        return
    unit = 0.01 * s.world_scale
    distance = math.sqrt(sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]))
    goal_error = math.sqrt(sum([(target[i] - s.desired_goal[i]) ** 2 for i in range(3)]))
    if goal_error > unit or distance <= 0.02 * unit or distance > budget * 0.4 * unit:
        return
    return robo.move_to(target, gripper=-1.0, arm=arm, step_clip=0.4 * unit, max_steps=budget)

recover({'states': [{'step': 35, 'steps_left': 15, 'tip_pos': (2.80134, 0.00135, 3.57599), 'tip_euler': (-1.57073, -0.00066, 0.19236), 'jaw_opening': 0.14598, 'object_pos': (2.83556, 0.00518, 3.56776), 'object_yaw': 0.14203, 'grasp_point': (2.80127, 0.00028, 3.57579), 'achieved_goal': (2.80127, 0.00028, 3.57929), 'desired_goal': (2.82903, 0.00135, 3.576), 'goal_dist': 0.02798, 'holding': True, 'success': False, 'terminated': False, 'truncated': False, 'world_scale': 5.0, 'place_point': (2.82903, 0.00135, 3.576), 'arm': 0, 'n_arms': 1}], 'event': {'name': 'move_to', 'arguments': {'arm': 0, 'xyz': [2.82903, 0.00135, 3.576], 'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': 0.020000000000000004, 'max_steps': 5}, 'outcome': {'arm': 0, 'target_xyz': [2.82903, 0.00135, 3.576], 'start_xyz': [2.7020833492279053, -0.036802250891923904, 3.581960678100586], 'final_xyz': [2.8013391494750977, 0.0013538411585614085, 3.5759918689727783], 'final_dist': 0.027690851985097596, 'reached': False, 'steps_used': 5, 'max_steps': 5, 'terminated': False, 'truncated': False, 'rot_kind': 'yaw', 'final_angle': 0.1923617546822417, 'angle_error': 0.0, 'angle_reached': True, 'step': 35}}, 'max_extra_steps': 6})