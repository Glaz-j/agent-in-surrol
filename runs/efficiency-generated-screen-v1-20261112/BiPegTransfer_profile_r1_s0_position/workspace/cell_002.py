def transfer_block():
    if not running():
        return
    mid_y = -0.5 * unit
    picked = False
    donor_high = None
    donor_x = None

    for attempt in range(2):
        if not running():
            return
        a = robo.state(0)
        b = robo.state(1)
        if b.holding:
            donor_high = b.tip_pos[2]
            donor_x = b.tip_pos[0]
            picked = True
            break
        if attempt > 0 and b.steps_left < 24:
            break
        if a.grasp_point is None or b.grasp_point is None:
            return
        g = list(b.grasp_point)
        donor_x = g[0]
        donor_high = min(ceiling, g[2] + 3.0 * unit)
        receiver_y = a.grasp_point[1] + mid_y - g[1]
        receiver_y = min(0.05 * scale, max(0.0, receiver_y))
        receiver_hover = [a.grasp_point[0], receiver_y, ceiling]
        source_hover = [g[0], g[1], min(ceiling, g[2] + unit)]
        dual(receiver_hover, 1.0, source_hover, 1.0, 1.0, 10,
             a.object_yaw + math.pi, b.object_yaw)
        if not running():
            return
        # Preserve a vertical final approach and exact grasp tolerance.
        result = drive(g, 1.0, 1, 0.5, 5)
        if not running():
            return
        if result is not None and not result.reached and result.final_dist > 0.3 * unit:
            fresh = robo.state(1)
            g = list(fresh.grasp_point)
            result = drive(g, 1.0, 1, 0.3, 2)
            donor_x = g[0]
            donor_high = min(ceiling, g[2] + 3.0 * unit)
        if not running():
            return
        if result is None or (not result.reached and result.final_dist > 0.35 * unit):
            continue
        jaws(True, 1, 3)
        # Faster motion is confined to the straight vertical lift.
        drive([donor_x, g[1], donor_high], -1.0, 1, 0.8, 6)
        report('source lift')
        if not running():
            return
        if robo.state(1).holding:
            picked = True
            break
        jaws(False, 1, 2)

    if not picked or not running():
        return

    a = robo.state(0)
    b = robo.state(1)
    carry_target = [donor_x, mid_y, donor_high]
    # Predict only the empty receiver's hover. Reobserve the actual grasp
    # link after the loaded carry because the bar can slide in the donor.
    receiver_x = a.grasp_point[0] + carry_target[0] - b.tip_pos[0]
    receiver_y = a.grasp_point[1] + carry_target[1] - b.tip_pos[1]
    receiver_y = min(0.05 * scale, max(0.0, receiver_y))
    dual([receiver_x, receiver_y, ceiling], 1.0, carry_target, -1.0,
         0.7, 10, a.object_yaw + math.pi)
    if not running():
        return
    if not robo.state(1).holding:
        recover_left()
        return
    report('midline carry')

    for handoff_attempt in range(2):
        if not running():
            return
        a = robo.state(0)
        handoff = list(a.grasp_point)
        result = drive([handoff[0], handoff[1], ceiling], 1.0, 0,
                       1.0, 5, a.object_yaw + math.pi)
        if not running():
            return
        if result is not None and not result.reached and result.final_dist > 0.15 * unit:
            # Correct the donor slightly rather than commanding an
            # unreachable receiver grasp across the midline.
            b = robo.state(1)
            correction = max(0.0, 0.08 * unit - handoff[1])
            if correction > 0.0:
                adjusted_y = min(0.0, b.tip_pos[1] + correction)
                drive([b.tip_pos[0], adjusted_y, b.tip_pos[2]], -1.0,
                      1, 0.4, 3)
                continue
        a = robo.state(0)
        handoff = list(a.grasp_point)
        result = drive(handoff, 1.0, 0, 0.4, 5)
        if not running():
            return
        if result is not None and not result.reached and result.final_dist > 0.3 * unit:
            continue
        grip = jaws(True, 0, 3)
        if not running():
            return
        if grip is not None and grip.jaws_blocked:
            break
        if handoff_attempt == 1 or robo.state().steps_left < 13:
            return
        jaws(False, 0, 1)
    else:
        return

    # Preserve the measured reliable handoff timing and upward-only retreat.
    jaws(False, 1, 2)
    if not running():
        return
    b = robo.state(1)
    drive([b.tip_pos[0], b.tip_pos[1], ceiling], 1.0, 1, 1.0, 3)
    report('handoff')
    if not running():
        return
    if robo.state(0).holding:
        deliver()
    else:
        recover_left()
    if running():
        # Do not confuse release with completion; use the native predicate.
        if not robo.state(0).holding and not robo.state(1).holding:
            jaws(False, 0, 2)
        if running():
            recover_left()

transfer_block()
report('final native state')