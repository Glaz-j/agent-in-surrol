def recover(ctx):
    s = robo.state(arm=1)
    if robo.done or s.success or s.terminated or s.truncated:
        return
    budget = min(6, int(ctx.get('max_extra_steps', 0)), s.steps_left - 2)
    if budget <= 0 or s.n_arms != 2 or s.holding:
        return
    event = ctx.get('event', {})
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if event.get('name') != 'move_to' or args.get('arm') != 1:
        return
    if args.get('gripper', -1.0) <= 0 or outcome.get('reached', True):
        return
    other = robo.state(arm=0)
    if other.holding:
        return
    g = s.grasp_point
    target = args.get('xyz')
    if g is None or target is None or len(target) != 3:
        return
    u = 0.01 * s.world_scale
    # Only continue this local vertical approach if its archived target
    # still agrees with the object; do not chase a displaced block.
    target_error = sum([(target[i] - g[i]) ** 2 for i in range(3)]) ** 0.5
    lateral = ((s.tip_pos[0] - g[0]) ** 2 + (s.tip_pos[1] - g[1]) ** 2) ** 0.5
    height = s.tip_pos[2] - g[2]
    if target_error > 0.1 * u or lateral > 0.15 * u:
        return
    if height <= 0.02 * u or height > 1.5 * u:
        return
    # The interrupted move already aligned the jaws. Keep that orientation,
    # finish the descent, and leave closing and lifting to the suffix.
    robo.move_to(list(g), gripper=1.0, arm=1,
                 tol=0.02 * u, step_clip=0.5 * u, max_steps=budget)
