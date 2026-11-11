def recover(ctx):
    s = robo.state()
    if robo.done or s.success or s.terminated or s.truncated or s.holding:
        return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0 or s.n_arms != 1 or s.grasp_point is None:
        return
    event = ctx.get('event', {})
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if event.get('name') != 'move_to' or outcome.get('reached', True):
        return
    if args.get('arm', 0) != 0 or args.get('gripper', -1) <= 0:
        return
    target = args.get('xyz')
    if target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    g = s.grasp_point
    # Do not chase a displaced needle: the archived lift target is fixed.
    drift = sum([(g[i] - target[i]) ** 2 for i in range(3)]) ** 0.5
    lateral = sum([(s.tip_pos[i] - g[i]) ** 2 for i in range(2)]) ** 0.5
    gap = s.tip_pos[2] - g[2]
    if drift > 0.1 * u or lateral > 0.2 * u:
        return
    if gap <= 0.02 * u or gap > 1.5 * u:
        return
    # The gripper is already open; stop exactly at the public grasp height.
    # This single primitive accounts for the entire extra-step allowance.
    robo.move_to(list(g), gripper=1.0, arm=0,
                 target_yaw=s.object_yaw, tol=0.02 * u,
                 step_clip=0.5 * u, max_steps=budget)
