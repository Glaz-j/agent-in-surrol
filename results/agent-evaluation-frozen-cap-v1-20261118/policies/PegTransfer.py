def peg_transfer():
    s = robo.state()
    u = 0.01 * s.world_scale

    def active():
        q = robo.state()
        return not (q.success or q.terminated or q.truncated) and q.steps_left > 0

    def move(target, grip, speed, limit, yaw=None, tol=None):
        if not active():
            return None
        kwargs = {}
        if yaw is not None:
            kwargs["target_yaw"] = float(yaw)
        if tol is not None:
            kwargs["tol"] = float(tol)
        return robo.move_to(
            list(map(float, target)),
            gripper=grip,
            step_clip=speed,
            max_steps=min(limit, robo.state().steps_left),
            **kwargs
        )

    def jaws(close, steps):
        if active():
            return robo.set_gripper(
                close, steps=min(steps, robo.state().steps_left)
            )

    if not active():
        return

    g = np.array(s.grasp_point, dtype=float)
    destination = np.array(
        s.place_point if s.place_point is not None else s.desired_goal,
        dtype=float,
    )
    high = g[2] + 3.5 * u
    yaw = s.object_yaw
    if yaw is not None:
        current_yaw = s.tip_euler[2]
        yaw = current_yaw + (yaw - current_yaw + math.pi / 2) % math.pi - math.pi / 2

    for attempt in range(2):
        hover = g.copy()
        hover[2] += 2.5 * u
        print("Approach", attempt + 1)
        result = move(hover, +1, 0.8 * u, 14, yaw, 0.04 * u)
        if not active():
            return
        if result is None or not result.reached:
            print("Hover unreachable")
            return

        result = move(g, +1, 0.3 * u, 11, yaw)
        if not active():
            return
        if result is None or not result.reached:
            print("Grasp point not reached")
            return

        jaws(True, 4)
        lift = g.copy()
        lift[2] = high
        move(lift, -1, 0.4 * u, 11)

        if not active():
            return
        q = robo.state()
        print("Lift", "holding:", q.holding, "steps left:", q.steps_left)
        if q.holding:
            break
        if attempt == 1 or q.steps_left < 24:
            print("Grasp did not latch")
            return

        jaws(False, 1)
        q = robo.state()
        g = np.array(q.grasp_point, dtype=float)
        high = g[2] + 3.5 * u
    else:
        return

    # Stay above the peg: lowering the block onto it can knock it away.
    transport = destination.copy()
    transport[2] = high
    print("Transport above target peg")
    result = move(transport, -1, 0.8 * u, 12)
    if not active():
        return

    if result is None or not result.reached:
        q = robo.state()
        if q.holding and q.steps_left > 6:
            result = move(
                transport, -1, 0.6 * u, q.steps_left - 6
            )
        if not active():
            return
        if result is None or not result.reached:
            print("Transport target not reached")
            return

    print("Release and settle")
    jaws(False, 6)
    if active():
        jaws(False, min(6, robo.state().steps_left))

    q = robo.state()
    print("Success:", q.success, "distance:", q.goal_dist, "steps:", q.step)


peg_transfer()