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
