def recover(ctx):
    event = ctx.get('event', {})
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if event.get('name') != 'move_to':
        return
    if args.get('arm', 0) != 1 or args.get('gripper', -1.0) <= 0:
        return
    if outcome.get('reached', True):
        return
    initial = robo.state()
    if robo.done or initial.success or initial.terminated or initial.truncated:
        return
    if initial.n_arms != 2:
        return
    s = robo.state(arm=1)
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0 or s.holding or initial.holding:
        return
    g = s.grasp_point
    target = args.get('xyz')
    if g is None or target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    # Only resume a short vertical approach to the same grasp location.
    target_error = sum([(target[i] - g[i]) ** 2 for i in range(3)]) ** 0.5
    lateral_error = sum([(s.tip_pos[i] - g[i]) ** 2 for i in range(2)]) ** 0.5
    height = s.tip_pos[2] - g[2]
    if target_error > 0.1 * u or lateral_error > 0.15 * u:
        return
    if height <= 0.02 * u or height > 1.5 * u:
        return
    # Leave closure, lift, and transfer to the archived suffix.
    robo.move_to(list(g), gripper=1.0, arm=1,
                 step_clip=0.5 * u, tol=0.02 * u, max_steps=budget)
