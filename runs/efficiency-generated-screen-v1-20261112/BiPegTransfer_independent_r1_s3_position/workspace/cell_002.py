def transfer():
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    if a.grasp_point is None or b.grasp_point is None:
        print('Missing grasp geometry')
        return
    initial0 = list(a.grasp_point)
    initial1 = list(b.grasp_point)
    separation_y = initial0[1] - initial1[1]
    donor_y = -0.5 * separation_y if separation_y > 0 else -0.3 * u
    donor_y = max(-0.8 * u, min(0.0, donor_y))
    receiver_hover_z = min(ceiling, initial0[2] + 4.3 * u)
    predicted_hover = [initial0[0],
                       max(0.0, initial0[1] + donor_y - initial1[1]),
                       receiver_hover_z]
    source_hover = [initial1[0], initial1[1], initial1[2] + u]
    pair = robo.move_to_both(predicted_hover, 1.0, source_hover, 1.0,
                            target_angle0=nearest_yaw(a),
                            target_angle1=nearest_yaw(b),
                            tol=0.06 * u, step_clip=u,
                            max_steps=min(10, a.steps_left))
    report('parallel approach')
    if not active():
        return

    high = min(ceiling, initial1[2] + 3.0 * u)
    for attempt in range(2):
        b = robo.state(1)
        if b.holding:
            break
        if not active() or b.grasp_point is None:
            return
        g = list(b.grasp_point)
        high = min(ceiling, g[2] + 3.0 * u)
        if attempt > 0 or not pair.second.reached:
            hover = [g[0], g[1], min(ceiling, g[2] + u)]
            r = motion(hover, 1.0, 1, 1.0, 5, 0.04, nearest_yaw(b))
            if r is None or not active():
                return
            if not r.reached:
                print('Source hover blocked')
                return
            g = list(robo.state(1).grasp_point)
            high = min(ceiling, g[2] + 3.0 * u)
        r = motion(g, 1.0, 1, 0.5, 6, 0.02, nearest_yaw(robo.state(1)))
        if r is None or not active():
            return
        if not r.reached:
            report('source descent incomplete')
            continue
        jaws(True, 1, 3)
        if not active():
            return
        motion([g[0], g[1], high], -1.0, 1, 0.7, 7, 0.04)
        report('source lift')
        if not active():
            return
        if robo.state(1).holding:
            break
        if robo.state().steps_left < 24:
            print('No verified source grasp; insufficient budget for a complete retry')
            return
    if not robo.state(1).holding or not active():
        return

    b = robo.state(1)
    r = motion([b.tip_pos[0], donor_y, high], -1.0, 1, 0.7, 9, 0.04)
    report('carry to handoff')
    if not active() or not robo.state(1).holding:
        return
    if r is None or not r.reached:
        print('Carry incomplete; using the measured handoff position')
    a = robo.state(0)
    b = robo.state(1)
    handoff = list(a.grasp_point)
    if handoff[1] < 0.0:
        correction_y = min(0.0, b.tip_pos[1] + 0.2 * u - handoff[1])
        motion([b.tip_pos[0], correction_y, b.tip_pos[2]], -1.0,
               1, 0.7, 3, 0.03)
        if not active() or not robo.state(1).holding:
            return
        a = robo.state(0)
        handoff = list(a.grasp_point)
    hover_z = min(ceiling, max(receiver_hover_z, handoff[2] + 0.4 * u))
    r = motion([handoff[0], handoff[1], hover_z], 1.0,
               0, 1.0, 5, 0.03, nearest_yaw(a))
    if r is None or not active():
        return
    if not r.reached:
        print('Receiver hover not reached; retaining donor grip')
        return
    handoff = list(robo.state(0).grasp_point)
    r = motion(handoff, 1.0, 0, 0.4, 5, 0.02)
    if r is None or not active():
        return
    if not r.reached:
        print('Receiver descent not reached; retaining donor grip')
        return
    jaws(True, 0, 3)
    if not active():
        return
    jaws(False, 1, 2)
    if not active():
        return
    b = robo.state(1)
    motion([b.tip_pos[0], b.tip_pos[1], ceiling], 1.0, 1, 1.0, 3, 0.06)
    report('handoff and upward retreat')
    if not active():
        return

    a = robo.state(0)
    if not a.holding:
        # A missed handoff is not treated as a successful transfer.
        # Attempt a fresh vertical receiver grasp only when still reachable.
        if a.grasp_point is None or a.steps_left < 12:
            return
        g = list(a.grasp_point)
        if g[1] < 0.0:
            return
        r = motion([g[0], g[1], min(ceiling, g[2] + u)],
                   1.0, 0, 1.0, 4, 0.03, nearest_yaw(a))
        if r is None or not active() or not r.reached:
            return
        g = list(robo.state(0).grasp_point)
        r = motion(g, 1.0, 0, 0.4, 4, 0.02)
        if r is None or not active() or not r.reached:
            return
        jaws(True, 0, 3)
        motion([g[0], g[1], min(ceiling, g[2] + 3.0 * u)],
               -1.0, 0, 0.7, 6, 0.04)
        if not active() or not robo.state(0).holding:
            return

    # This task tracks the block base. Compensate the observed grasp offset
    # instead of assuming that the block has not slid inside either jaw.
    for correction in range(2):
        if not active():
            return
        a = robo.state(0)
        if not a.holding:
            break
        if a.object_pos is not None:
            dx = a.desired_goal[0] - a.object_pos[0]
            dy = a.desired_goal[1] - a.object_pos[1]
            if correction > 0 and math.hypot(dx, dy) <= 0.10 * u:
                break
            target = [a.tip_pos[0] + dx, a.tip_pos[1] + dy, a.tip_pos[2]]
        else:
            destination = a.place_point if a.place_point is not None else a.desired_goal
            target = [destination[0], destination[1], a.tip_pos[2]]
        available = max(1, a.steps_left - 6)
        r = motion(target, -1.0, 0, 0.7,
                   min(10 if correction == 0 else 4, available), 0.03)
        if r is None or not active():
            return
        if not r.reached:
            report('delivery incomplete')
    report('delivery at carry height')
    jaws(False, 0, 6)
    if active():
        jaws(False, 0, min(6, robo.state().steps_left))
    report('native final result')

transfer()
