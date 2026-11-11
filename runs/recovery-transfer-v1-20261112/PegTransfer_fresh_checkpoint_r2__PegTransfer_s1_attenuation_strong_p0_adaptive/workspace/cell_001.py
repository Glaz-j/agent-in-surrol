def recover(ctx):
    s = robo.state()
    if robo.done or s.success or s.terminated or s.truncated:
        return
    budget = min(6, s.steps_left - 2, int(ctx.get("max_extra_steps", 0)))
    if budget <= 0 or not s.holding or s.n_arms != 1:
        return
    event = ctx.get("event", {})
    if event.get("name") != "move_to":
        return
    args = event.get("arguments", {})
    target = args.get("xyz")
    if target is None or len(target) != 3:
        return
    if args.get("arm", 0) != 0 or args.get("gripper", 1.0) >= 0:
        return
    u = 0.01 * s.world_scale
    p = s.place_point
    if p is None:
        return
    # Only resume a short, already elevated transport over the placing peg.
    if abs(target[2] - s.tip_pos[2]) > 0.2 * u:
        return
    if target[2] < p[2] + u:
        return
    planar_error = ((target[0] - p[0]) ** 2 + (target[1] - p[1]) ** 2) ** 0.5
    if planar_error > 0.5 * u:
        return
    distance = sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]) ** 0.5
    if distance <= 0.02 * u or distance > budget * 0.8 * u:
        return
    # One bounded call; preserve the grasp and leave release to the suffix.
    try:
        robo.move_to(list(target), gripper=-1.0, arm=0,
                     step_clip=0.8 * u, tol=0.02 * u,
                     max_steps=budget)
    except BaseException:
        return
