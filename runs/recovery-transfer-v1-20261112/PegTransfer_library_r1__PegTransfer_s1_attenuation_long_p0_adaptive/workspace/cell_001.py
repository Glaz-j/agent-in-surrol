def recover(ctx):
    s = robo.state()
    if robo.done or s.success or s.terminated or s.truncated:
        return
    budget = min(6, s.steps_left - 2, int(ctx.get('max_extra_steps', 0)))
    if budget <= 0 or robo.task != 'PegTransfer' or not s.holding:
        return
    event = ctx.get('event', {})
    args = event.get('arguments', {})
    outcome = event.get('outcome', {})
    if event.get('name') != 'move_to' or outcome.get('reached', True):
        return
    if args.get('arm', 0) != 0 or args.get('gripper', 1) >= 0:
        return
    previous_target = args.get('xyz')
    if previous_target is None or s.place_point is None:
        return
    u = 0.01 * s.world_scale
    if abs(previous_target[2] - s.tip_pos[2]) > 0.2 * u:
        return
    intended_error = sum([(previous_target[i] - s.place_point[i]) ** 2 for i in range(2)]) ** 0.5
    if intended_error > 0.5 * u:
        return
    # Align the tracked block base, not merely the tool, over the peg.
    delta = [s.desired_goal[i] - s.achieved_goal[i] for i in range(2)]
    distance = sum([v * v for v in delta]) ** 0.5
    tolerance = 0.1 * u
    if distance <= tolerance or distance > budget * u:
        return
    target = [s.tip_pos[0] + delta[0], s.tip_pos[1] + delta[1], s.tip_pos[2]]
    allowance = min(budget, max(1, int(distance / u) + 1))
    # One bounded continuation only; the archived suffix owns release/settling.
    robo.move_to(target, gripper=-1.0, arm=0, tol=tolerance,
                 step_clip=u, max_steps=allowance)
