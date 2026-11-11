def recover(ctx):
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    progress = event.get('outcome', {})
    if progress.get('reached', True):
        return
    if progress.get('terminated', False) or progress.get('truncated', False):
        return
    arm = args.get('arm', 0)
    initial = robo.state()
    if robo.done or initial.success or initial.terminated or initial.truncated:
        return
    if arm not in range(initial.n_arms):
        return
    s = robo.state(arm=arm)
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0 or s.holding or args.get('gripper', -1.0) <= 0:
        return
    for other in range(s.n_arms):
        if other != arm and robo.state(arm=other).holding:
            return
    g = s.grasp_point
    target = args.get('xyz')
    start = progress.get('start_xyz')
    if g is None or target is None or start is None:
        return
    u = 0.01 * s.world_scale
    if sum([(target[i] - g[i]) ** 2 for i in range(3)]) > (0.1 * u) ** 2:
        return
    if sum([(s.tip_pos[i] - g[i]) ** 2 for i in range(2)]) > (0.15 * u) ** 2:
        return
    gap = s.tip_pos[2] - g[2]
    if gap <= 0.02 * u or gap > 1.5 * u:
        return
    if start[2] - s.tip_pos[2] < 0.05 * u:
        return
    if s.jaw_opening < 0.4:
        return
    # Continue only the short, already aligned vertical approach. The
    # archived close/lift remains responsible for acquiring the block.
    # A larger travel cap offsets servo lag; the exact stopping tolerance
    # remains unchanged, and no extra gripper or transport steps are used.
    try:
        robo.move_to(list(g), gripper=1.0, arm=arm,
                     tol=0.02 * u, step_clip=0.8 * u,
                     max_steps=budget)
    except BaseException:
        return