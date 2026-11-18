def policy():
    s0, s1 = robo.state(arm=0), robo.state(arm=1)
    u = 0.01 * s0.world_scale
    ceiling = 0.745 * s0.world_scale

    def active():
        s = robo.state()
        return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

    def move(arm, point, grip, speed, limit, yaw=None, tol=None):
        if not active():
            return None
        kwargs = {}
        if yaw is not None:
            kwargs["target_yaw"] = float(yaw)
        if tol is not None:
            kwargs["tol"] = tol
        return robo.move_to(
            list(point), gripper=grip, arm=arm,
            step_clip=speed * u,
            max_steps=min(limit, robo.state().steps_left),
            **kwargs
        )

    def both(p0, grip0, p1, grip1, speed, limit, yaw0=None, yaw1=None):
        if not active():
            return None
        return robo.move_to_both(
            list(p0), grip0, list(p1), grip1,
            target_angle0=yaw0, target_angle1=yaw1,
            step_clip=speed * u,
            tol=0.04 * u,
            max_steps=min(limit, robo.state().steps_left),
        )

    def jaw(arm, close, steps):
        if active():
            return robo.set_gripper(
                close, arm=arm, steps=min(steps, robo.state().steps_left)
            )

    if not active():
        return

    g0 = np.array(s0.grasp_point, dtype=float)
    g1 = np.array(s1.grasp_point, dtype=float)
    separation = g0 - g1
    high = min(g1[2] + 3.0 * u, ceiling - 0.1 * u)

    carry = g1.copy()
    carry[1] = -0.5 * separation[1]
    carry[2] = high

    receiver_hover = carry + separation
    receiver_hover[2] = min(ceiling, receiver_hover[2] + 0.043 * s0.world_scale)

    source_hover = g1.copy()
    source_hover[2] = min(ceiling, g1[2] + 1.5 * u)

    print("Approach source and stage receiving arm")
    both(receiver_hover, 1.0, source_hover, 1.0, 1.0, 10,
         s0.object_yaw, s1.object_yaw)
    if not active():
        return

    g1 = np.array(robo.state(arm=1).grasp_point, dtype=float)
    descent = move(1, g1, 1.0, 0.5, 6,
                   yaw=robo.state(arm=1).object_yaw)
    if not active():
        return
    if descent is None or not descent.reached:
        if np.linalg.norm(np.array(robo.state(arm=1).tip_pos) - g1) > 0.04 * u:
            return

    jaw(1, True, 3)
    if not active():
        return

    lift = g1.copy()
    lift[2] = high
    move(1, lift, -1.0, 0.7, 7)
    if not active():
        return

    if not robo.state(arm=1).holding:
        lift[2] = min(ceiling, high + 0.35 * u)
        move(1, lift, -1.0, 0.4, 3)
        if not active() or not robo.state(arm=1).holding:
            print("Source grasp did not attach")
            return
        high = float(robo.state(arm=1).tip_pos[2])

    print("Carry to handoff")
    # Center the live grasp links, accounting for any source-grasp slip.
    a0, a1 = robo.state(arm=0), robo.state(arm=1)
    carry = np.array(a1.tip_pos, dtype=float)
    midpoint_y = 0.5 * (a0.grasp_point[1] + a1.grasp_point[1])
    carry[1] -= midpoint_y
    carry[2] = high
    move(1, carry, -1.0, 0.7, 9)
    if not active():
        return
    if not robo.state(arm=1).holding:
        print("Object lost during source transport")
        return

    # Correct the receiving hover using the object's actual post-carry pose.
    a0 = robo.state(arm=0)
    receive = np.array(a0.grasp_point, dtype=float)
    hover = receive.copy()
    hover[2] = min(ceiling, receive[2] + 0.9 * u)
    move(0, hover, 1.0, 1.0, 4, yaw=a0.object_yaw)
    if not active():
        return

    receive = np.array(robo.state(arm=0).grasp_point, dtype=float)
    descent = move(0, receive, 1.0, 0.4, 4,
                   yaw=robo.state(arm=0).object_yaw)
    if not active():
        return
    if descent is None or not descent.reached:
        if np.linalg.norm(np.array(robo.state(arm=0).tip_pos) - receive) > 0.04 * u:
            return

    print("Close receiver, release donor")
    jaw(0, True, 3)
    if not active():
        return
    jaw(1, False, 2)
    if not active():
        return

    # Retreat vertically, never through or below the bar.
    donor = np.array(robo.state(arm=1).tip_pos, dtype=float)
    donor[2] = min(ceiling, donor[2] + 1.2 * u)
    receiver = np.array(robo.state(arm=0).tip_pos, dtype=float)
    both(receiver, -1.0, donor, 1.0, 1.0, 3)
    if not active():
        return

    if not robo.state(arm=0).holding:
        receiver[2] = min(ceiling, receiver[2] + 0.25 * u)
        move(0, receiver, -1.0, 0.4, 2)
        if not active() or not robo.state(arm=0).holding:
            print("Receiving grasp did not attach")
            return

    print("Deliver above target peg")
    s = robo.state(arm=0)
    target = np.array(
        s.place_point if s.place_point is not None else s.desired_goal,
        dtype=float
    )
    target[2] = s.tip_pos[2]
    remaining = s.steps_left
    move(0, target, -1.0, 0.7, max(1, remaining - 6))
    if not active():
        return

    s = robo.state(arm=0)
    if np.linalg.norm(np.array(s.tip_pos[:2]) - target[:2]) > 0.08 * u:
        if s.steps_left > 3:
            move(0, target, -1.0, 0.7, s.steps_left - 3)
    if not active():
        return

    jaw(0, False, 6)
    while active():
        jaw(0, False, min(4, robo.state().steps_left))

policy()