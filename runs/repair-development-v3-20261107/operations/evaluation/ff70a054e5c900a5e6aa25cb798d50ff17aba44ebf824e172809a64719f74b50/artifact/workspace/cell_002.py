def transfer_block():
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    if a.grasp_point is None or b.grasp_point is None:
        print('Missing grasp geometry; no motion planned')
        return
    g = list(b.grasp_point)
    hover_receiver = [a.grasp_point[0], 0.32 * unit, ceiling]
    hover_donor = [g[0], g[1], min(ceiling, g[2] + 2.0 * unit)]
    pair = robo.move_to_both(hover_receiver, 1.0, hover_donor, 1.0,
                            target_angle0=a.object_yaw + math.pi,
                            target_angle1=b.object_yaw,
                            step_clip=unit,
                            max_steps=min(8, b.steps_left))
    print('approach', pair.first.reached, pair.second.reached, robo.state(0).step)
    if not active():
        return
    if not pair.second.reached:
        m = move_tip(hover_donor, 1.0, 1, unit, 3)
        if m is None or not m.reached:
            print('Source hover unreachable')
            return

    acquired = False
    carry_z = g[2] + 3.0 * unit
    for attempt in range(2):
        if not active():
            return
        if attempt == 1:
            if robo.state(1).steps_left < 29:
                print('Insufficient budget for a source retry and delivery')
                return
            b = robo.state(1)
            g = list(b.grasp_point)
            retry_hover = [g[0], g[1], min(ceiling, b.tip_pos[2])]
            m = move_tip(retry_hover, 1.0, 1, unit, 2, b.object_yaw)
            if m is None or not m.reached:
                return
        b = robo.state(1)
        g = list(b.grasp_point)
        carry_z = min(ceiling - 0.1 * unit, g[2] + 3.0 * unit)
        m = move_tip(g, 1.0, 1, 0.5 * unit, 7, b.object_yaw)
        if m is None:
            return
        if not m.reached:
            print('Source descent did not reach the grasp point')
            return
        if not active():
            return
        # Refresh after descent: the object may have shifted during approach.
        b = robo.state(1)
        fresh = list(b.grasp_point)
        error = math.sqrt(sum([(fresh[i] - b.tip_pos[i]) ** 2 for i in range(3)]))
        if error > 0.02 * unit:
            m = move_tip(fresh, 1.0, 1, 0.3 * unit, 2)
            if m is None or not m.reached:
                return
            g = fresh
            carry_z = min(ceiling - 0.1 * unit, g[2] + 3.0 * unit)
        jaws(True, 1, 4 if attempt == 0 else 3)
        if not active():
            return
        m = move_tip([g[0], g[1], carry_z], -1.0, 1,
                     (0.7 if attempt == 0 else 0.8) * unit, 6)
        if not active():
            return
        b = robo.state(1)
        print('source lift', b.holding, b.jaw_opening, b.steps_left)
        if b.holding:
            if m is None or not m.reached:
                print('Holding, but lift clearance not reached')
                return
            acquired = True
            break
    if not acquired:
        print('Source pickup failed; handoff suppressed')
        return

    b = robo.state(1)
    m = move_tip([b.tip_pos[0], -0.5 * unit, carry_z], -1.0,
                 1, 0.7 * unit, 8)
    if m is None or not active():
        return
    if not m.reached or not robo.state(1).holding:
        print('Midline carry incomplete or donor lost ownership')
        return

    a = robo.state(0)
    handoff = list(a.grasp_point)
    if handoff[1] < -0.004 * a.world_scale:
        print('Receiver grasp point outside reachable handoff region')
        return
    m = move_tip([handoff[0], handoff[1], ceiling], 1.0, 0,
                 unit, 4, a.object_yaw + math.pi)
    if m is None or not m.reached or not active():
        return
    if not robo.state(1).holding:
        return
    # Descend vertically only after the receiver is above the current grasp link.
    a = robo.state(0)
    live_handoff = list(a.grasp_point)
    lateral = math.hypot(live_handoff[0] - a.tip_pos[0],
                         live_handoff[1] - a.tip_pos[1])
    if lateral > 0.02 * unit:
        m = move_tip([live_handoff[0], live_handoff[1], ceiling],
                     1.0, 0, unit, 2)
        if m is None or not m.reached:
            return
    m = move_tip(live_handoff, 1.0, 0, 0.4 * unit, 4)
    if m is None or not m.reached or not active():
        return
    jaws(True, 0, 3)
    if not active():
        return
    jaws(False, 1, 2)
    if not active():
        return
    b = robo.state(1)
    m = move_tip([b.tip_pos[0], b.tip_pos[1], ceiling], 1.0,
                 1, unit, 2)
    if not active():
        return
    a = robo.state(0)
    print('handoff ownership', a.holding, robo.state(1).holding, a.steps_left)
    if not a.holding:
        print('Receiver not holding; delivery suppressed')
        return
    if m is None or not m.reached:
        print('Donor retreat incomplete; avoiding lateral collision')
        return

    destination = a.place_point
    if destination is None:
        destination = a.desired_goal
    transport = [destination[0], destination[1], a.tip_pos[2]]
    allowance = max(0, a.steps_left - 2)
    m = move_tip(transport, -1.0, 0, 0.7 * unit, allowance)
    if m is None or not active():
        return
    if not m.reached or not robo.state(0).holding:
        print('Delivery pose or ownership not confirmed')
        return
    # Fixture placement: release at carry height, never descend onto the peg.
    jaws(False, 0, 6)

transfer_block()
final_state = robo.state(0)
print('native result', final_state.success, 'steps', final_state.step,
      'remaining', final_state.steps_left, 'goal distance', final_state.goal_dist)
