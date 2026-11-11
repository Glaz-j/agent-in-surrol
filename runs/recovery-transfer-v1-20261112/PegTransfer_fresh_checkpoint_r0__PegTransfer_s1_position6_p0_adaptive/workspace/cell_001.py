def recover(ctx):
    s = robo.state()
    if robo.done or s.success or s.terminated or s.truncated:
        return
    budget = min(6, s.steps_left - 2, int(ctx.get('max_extra_steps', 0)))
    if budget <= 0 or not s.holding or s.n_arms != 1:
        return
    event = ctx.get('event', {})
    if event.get('name') != 'move_to':
        return
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if outcome.get('reached', False):
        return
    if args.get('arm', 0) != 0 or args.get('gripper', 1.0) >= 0:
        return
    target = args.get('xyz')
    if target is None or len(target) != 3 or s.place_point is None:
        return
    u = 0.01 * s.world_scale
    # Only resume a high, nearly horizontal delivery to the release column.
    if abs(target[2] - s.tip_pos[2]) > 0.2 * u:
        return
    if target[2] <= s.place_point[2] + u:
        return
    lateral_error = sum([(target[i] - s.place_point[i]) ** 2 for i in range(2)]) ** 0.5
    if lateral_error > 0.5 * u:
        return
    distance = sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]) ** 0.5
    if distance <= 0.02 * u:
        return
    # Keep the archived destination and grip; leave release to the suffix.
    robo.move_to(list(target), gripper=-1.0, arm=0,
                 step_clip=0.8 * u, max_steps=budget)
