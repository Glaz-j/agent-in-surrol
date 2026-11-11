def recover(ctx):
    s = robo.state()
    if robo.done or s.success or s.terminated or s.truncated:
        return
    budget = min(6, s.steps_left - 2, int(ctx.get('max_extra_steps', 0)))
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
    if arm != 0 or s.n_arms != 1 or not s.holding:
        return
    if args.get('gripper', 1.0) >= 0:
        return
    xyz = args.get('xyz')
    if xyz is None or len(xyz) != 3 or s.place_point is None:
        return
    target = [float(xyz[0]), float(xyz[1]), float(xyz[2])]
    u = 0.01 * s.world_scale
    # Only finish a short horizontal carry to the existing release waypoint.
    # Do not descend onto the peg or release the held block in this helper.
    if abs(target[2] - s.tip_pos[2]) > 0.1 * u:
        return
    if target[2] < s.desired_goal[2] + u:
        return
    site_error = ((target[0] - s.place_point[0]) ** 2 +
                  (target[1] - s.place_point[1]) ** 2) ** 0.5
    if not site_error <= 0.3 * u:
        return
    distance = sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]) ** 0.5
    if not 0.02 * u < distance <= min(3.0 * u, budget * u):
        return
    # The final short carry uses the legal travel cap to leave settling time
    # for the unchanged release suffix; the jaws remain closed throughout.
    robo.move_to(target, gripper=-1.0, arm=0, tol=0.04 * u,
                 step_clip=u, max_steps=budget)
