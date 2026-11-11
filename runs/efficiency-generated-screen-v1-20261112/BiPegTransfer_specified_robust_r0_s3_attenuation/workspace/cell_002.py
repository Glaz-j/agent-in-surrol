def transfer():
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    source = list(b.grasp_point)
    carry_z = min(source[2] + 3.0*u, ceiling - 0.04*u)
    # The midline belongs to the robot workspace, not to the board.
    carry_y = -0.5*u
    predicted_y = a.grasp_point[1] + carry_y - source[1]
    stage0 = [a.grasp_point[0], max(0.05*u, predicted_y), ceiling]
    stage1 = [source[0], source[1], source[2] + 1.2*u]
    paired(stage0, 1.0, stage1, 1.0, u,
           a.object_yaw + math.pi, b.object_yaw)
    print('approach', robo.state().step)

    acquired = False
    for attempt in range(2):
        if not active():
            return
        if attempt > 0:
            if robo.state().steps_left < 23:
                break
            jaws(False, 1, 2)
            source = list(robo.state(1).grasp_point)
            carry_z = min(source[2] + 3.0*u, ceiling - 0.04*u)
            go([source[0], source[1], source[2] + 1.2*u],
               1.0, 1, u, 0.03*u, robo.state(1).object_yaw)
        reached = go(source, 1.0, 1, 0.5*u, 0.02*u)
        if not active():
            return
        # Contact can limit the last millimetres even in successful grasps.
        if not reached and distance(robo.state(1).tip_pos, source) > 0.28*u:
            continue
        jaws(True, 1, 3)
        go([source[0], source[1], carry_z], -1.0, 1, 0.7*u, 0.03*u)
        if not active():
            return
        if robo.state(1).holding:
            acquired = True
            break
    print('lift', robo.state().step, robo.state(1).holding)
    if not acquired or not active():
        return

    # Move the receiving tool only above the bar; account for lift-induced slip.
    a = robo.state(0)
    b = robo.state(1)
    carry_z = b.tip_pos[2]
    destination1 = [b.tip_pos[0], carry_y, carry_z]
    stage0 = [a.grasp_point[0],
              max(0.05*u, a.grasp_point[1] + carry_y - b.tip_pos[1]),
              ceiling]
    paired(stage0, 1.0, destination1, -1.0, 0.7*u,
           a.object_yaw + math.pi, None)
    if not active():
        return
    if not robo.state(1).holding:
        return

    # Correct the receiver against the current link, not the initial offset.
    h = list(robo.state(0).grasp_point)
    if h[1] < 0.02*u:
        b = robo.state(1)
        adjusted_y = min(-0.05*u, b.tip_pos[1] + 0.15*u - h[1])
        go([b.tip_pos[0], adjusted_y, b.tip_pos[2]],
           -1.0, 1, 0.7*u, 0.02*u)
        if not active():
            return
        h = list(robo.state(0).grasp_point)
    ready = False
    for attempt in range(2):
        if not active():
            return
        if attempt > 0:
            if robo.state().steps_left < 13:
                break
            jaws(False, 0, 2)
        a = robo.state(0)
        h = list(a.grasp_point)
        aligned = go([h[0], h[1], ceiling], 1.0, 0, u,
                     0.02*u, a.object_yaw + math.pi)
        if not active():
            return
        if not aligned:
            continue
        # Refresh after any staging movement; lateral insertion is avoided.
        h = list(robo.state(0).grasp_point)
        reached = go(h, 1.0, 0, 0.4*u, 0.02*u)
        if not active():
            return
        if not reached and distance(robo.state(0).tip_pos, h) > 0.08*u:
            continue
        contact = jaws(True, 0, 3)
        if not active():
            return
        if contact is not None and contact.jaws_blocked:
            ready = True
            break
    if not ready or not active():
        return
    jaws(False, 1, 2)
    if not active():
        return
    # Clear the old fingers upward before any lateral delivery motion.
    b = robo.state(1)
    go([b.tip_pos[0], b.tip_pos[1], ceiling], 1.0, 1, u, 0.03*u)
    if not active():
        return
    if not robo.state(0).holding:
        jaws(True, 0, 2)
    if not active() or not robo.state(0).holding:
        return
    print('handoff', robo.state().step)

    a = robo.state(0)
    destination = a.place_point
    if destination is None:
        destination = a.desired_goal
    target = [destination[0], destination[1], a.tip_pos[2]]
    arrived = go(target, -1.0, 0, 0.7*u, 0.02*u)
    if not active():
        return
    if not arrived:
        # Do not drop at an unfinished transport target.
        arrived = go(target, -1.0, 0, 0.5*u, 0.03*u)
    if active() and arrived:
        jaws(False, 0, 6)
        # Settling is only extended when native success has not yet fired.
        if active():
            jaws(False, 0, min(4, robo.state().steps_left))
