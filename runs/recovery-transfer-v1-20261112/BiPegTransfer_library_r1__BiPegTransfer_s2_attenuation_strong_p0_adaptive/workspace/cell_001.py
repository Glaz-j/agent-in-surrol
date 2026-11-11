def recover(ctx):
    s0 = robo.state()
    if robo.done or s0.success or s0.terminated or s0.truncated:
        return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s0.steps_left - 2)
    if budget <= 0:
        return
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if outcome.get('reached', True):
        return
    arm = args.get('arm', 0)
    if arm not in range(s0.n_arms):
        return
    s = robo.state(arm=arm)
    if s.holding or s.success or s.terminated or s.truncated:
        return
    if args.get('gripper', -1.0) <= 0 or s.jaw_opening < 0.4:
        return
    g = s.grasp_point
    target = args.get('xyz')
    if g is None or target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    target_error = sum([(target[i] - g[i]) ** 2 for i in range(3)]) ** 0.5
    lateral_error = sum([(s.tip_pos[i] - g[i]) ** 2 for i in range(2)]) ** 0.5
    height = s.tip_pos[2] - g[2]
    if target_error > 0.2 * u or lateral_error > 0.2 * u:
        return
    if height <= 0.02 * u or height > 1.5 * u:
        return
    # Finish the interrupted vertical approach; do not close, lift, or transfer.
    # One bounded call accounts for the entire recovery step allowance.
    try:
        robo.move_to(list(g), gripper=1.0, arm=arm,
                     tol=0.02 * u, step_clip=0.8 * u,
                     max_steps=budget)
    except (RuntimeError, ValueError):
        return
