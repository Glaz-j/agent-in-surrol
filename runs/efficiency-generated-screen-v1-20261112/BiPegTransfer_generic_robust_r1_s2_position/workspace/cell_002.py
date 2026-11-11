def transfer():
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    if a.grasp_point is None or b.grasp_point is None:
        print('No public grasp geometry available')
        return

    high = min(b.grasp_point[2] + 3.0 * u, ceiling - 0.2 * u)
    # Center the two object grasp links on the shared workspace boundary.
    middle = 0.5 * (a.grasp_point[1] + b.grasp_point[1])
    receive_y = max(0.2 * u, min(0.7 * u, a.grasp_point[1] - middle))
    waiting = [a.grasp_point[0], receive_y,
               min(ceiling, a.grasp_point[2] + 3.8 * u)]

    for attempt in range(2):
        if not active() or robo.state(1).holding:
            break
        b = robo.state(1)
        g = list(b.grasp_point)
        high = min(g[2] + 3.0 * u, ceiling - 0.2 * u)
        hover = [g[0], g[1], min(ceiling, g[2] + 1.2 * u)]
        if attempt == 0:
            paired(waiting, 1.0, hover, 1.0, 1.0, 10,
                   aligned_angle(robo.state(0)), aligned_angle(b))
        else:
            if b.steps_left < 24:
                break
            jaws(False, 1, 2)
            motion(hover, 1.0, 1, 1.0, 6, 0.04 * u, aligned_angle(b))
        if not active():
            return
        # Re-read before contact; never descend below the public grasp point.
        b = robo.state(1)
        g = list(b.grasp_point)
        high = min(g[2] + 3.0 * u, ceiling - 0.2 * u)
        approach = motion(g, 1.0, 1, 0.5, 6)
        if not active():
            return
        if approach is not None and not approach.reached:
            b = robo.state(1)
            horizontal = math.hypot(b.tip_pos[0] - g[0], b.tip_pos[1] - g[1])
            # Small positive vertical residuals can be contact-limited, as in
            # the public successful traces. Larger errors require correction.
            if horizontal > 0.06 * u or b.tip_pos[2] - g[2] > 0.30 * u:
                g = list(b.grasp_point)
                motion(g, 1.0, 1, 0.3, 3)
        jaws(True, 1, 3)
        if not active():
            return
        b = robo.state(1)
        motion([b.tip_pos[0], b.tip_pos[1], high], -1.0, 1, 0.9, 6, 0.04 * u)
        report('source lift')

    if not active():
        return
    if not robo.state(1).holding:
        print('Source acquisition unconfirmed after bounded recovery')
        return

    a = robo.state(0)
    b = robo.state(1)
    middle = 0.5 * (a.grasp_point[1] + b.grasp_point[1])
    donor_y = max(-1.0 * u, min(-0.1 * u, b.tip_pos[1] - middle))
    shift_y = donor_y - b.tip_pos[1]
    donor_target = [b.tip_pos[0], donor_y, b.tip_pos[2]]
    receiver_hover = [a.grasp_point[0],
                      max(0.0, a.grasp_point[1] + shift_y),
                      min(ceiling, a.grasp_point[2] + 0.8 * u)]
    carry = paired(receiver_hover, 1.0, donor_target, -1.0, 0.7, 10,
                   aligned_angle(a))
    if not active():
        return
    if carry is not None and not carry.second.reached and robo.state(1).holding:
        motion(donor_target, -1.0, 1, 0.7, 3, 0.04 * u)
    report('midline carry')

    # Sliding changes the receiving link position: correct ABOVE the live link,
    # then descend vertically. Keep the donor closed throughout acquisition.
    contact = False
    for attempt in range(2):
        if not active():
            return
        a = robo.state(0)
        if attempt > 0:
            if a.steps_left < 13:
                break
            jaws(False, 0, 2)
            a = robo.state(0)
        hand = list(a.grasp_point)
        hover = [hand[0], hand[1], min(ceiling, hand[2] + 0.8 * u)]
        r = motion(hover, 1.0, 0, 1.0, 5, 0.03 * u, aligned_angle(a))
        if not active():
            return
        if r is not None and not r.reached:
            motion(hover, 1.0, 0, 0.5, 2, 0.03 * u)
        hand = list(robo.state(0).grasp_point)
        r = motion(hand, 1.0, 0, 0.4, 5)
        if not active():
            return
        if r is not None and not r.reached and r.final_dist > 0.15 * u:
            motion(list(robo.state(0).grasp_point), 1.0, 0, 0.3, 2)
        grip_result = jaws(True, 0, 3)
        if not active():
            return
        if grip_result is not None and grip_result.jaws_blocked:
            contact = True
            break
    if not contact:
        report('receiver contact uncertain')

    # New jaws close first; allow activation to transfer before moving the donor.
    jaws(False, 1, 2)
    if not active():
        return
    b = robo.state(1)
    retreat = [b.tip_pos[0], b.tip_pos[1],
               min(ceiling, b.tip_pos[2] + 1.0 * u)]
    motion(retreat, 1.0, 1, 1.0, 3, 0.04 * u)
    if not active():
        return
    report('handoff')

    if not robo.state(0).holding:
        # A delayed constraint may need a little vertical separation.
        a = robo.state(0)
        motion([a.tip_pos[0], a.tip_pos[1], min(ceiling, a.tip_pos[2] + 0.5 * u)],
               -1.0, 0, 0.5, 2, 0.04 * u)
    if not active():
        return
    if not robo.state(0).holding and robo.state(0).steps_left >= 12:
        # Recover a dropped object locally, using its current link rather than
        # any pre-handoff coordinates.
        jaws(False, 0, 2)
        a = robo.state(0)
        hand = list(a.grasp_point)
        recover_high = min(ceiling - 0.2 * u, hand[2] + 3.0 * u)
        motion([hand[0], hand[1], min(ceiling, hand[2] + 0.8 * u)],
               1.0, 0, 1.0, 4, 0.04 * u, aligned_angle(a))
        motion(list(robo.state(0).grasp_point), 1.0, 0, 0.4, 4)
        jaws(True, 0, 3)
        a = robo.state(0)
        motion([a.tip_pos[0], a.tip_pos[1], recover_high], -1.0, 0, 0.7, 5, 0.04 * u)
    if not active():
        return
    if not robo.state(0).holding:
        report('handoff acquisition unconfirmed')
        return

    a = robo.state(0)
    destination = a.place_point if a.place_point is not None else a.desired_goal
    target = [destination[0], destination[1], a.tip_pos[2]]
    delivery = motion(target, -1.0, 0, 0.7, max(1, a.steps_left - 3), 0.04 * u)
    if not active():
        return
    if delivery is not None and not delivery.reached and robo.state(0).steps_left > 3:
        motion(target, -1.0, 0, 0.5, min(3, robo.state(0).steps_left - 2))
    report('over destination')
    # Never lower onto the peg: release at carry height and allow settling.
    jaws(False, 0, 6)
    if active():
        jaws(False, 0, min(4, robo.state(0).steps_left))
    report('release')

transfer()
