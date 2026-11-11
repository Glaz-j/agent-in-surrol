def recover(ctx):
    s = robo.state()
    if robo.done or s.success or s.terminated or s.truncated:
        return
    budget = min(6, s.steps_left - 2, int(ctx.get('max_extra_steps', 0)))
    if budget <= 0 or s.n_arms != 1 or not s.holding:
        return
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    progress = event.get('outcome', {})
    if progress.get('reached', True):
        return
    if args.get('arm', 0) != 0 or args.get('gripper', 1.0) >= 0:
        return
    target = args.get('xyz')
    if target is None or len(target) != 3 or s.place_point is None:
        return
    u = 0.01 * s.world_scale
    # Only repair the nearly completed, level transport above the peg.
    lateral_error = sum([(target[i] - s.place_point[i]) ** 2 for i in range(2)]) ** 0.5
    if lateral_error > 0.5 * u or abs(target[2] - s.tip_pos[2]) > 0.25 * u:
        return
    if target[2] <= s.place_point[2]:
        return
    remaining = sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]) ** 0.5
    tolerance = 0.05 * u
    if remaining <= tolerance or remaining > budget * u:
        return
    # The short residual traverse uses the legal speed cap to leave time
    # for the archived release and settling; the jaws stay closed throughout.
    robo.move_to(list(target), gripper=-1.0, arm=0,
                 tol=tolerance, step_clip=u, max_steps=budget)
