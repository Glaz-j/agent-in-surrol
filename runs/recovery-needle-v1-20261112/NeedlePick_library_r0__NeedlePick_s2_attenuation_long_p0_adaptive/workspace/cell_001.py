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
