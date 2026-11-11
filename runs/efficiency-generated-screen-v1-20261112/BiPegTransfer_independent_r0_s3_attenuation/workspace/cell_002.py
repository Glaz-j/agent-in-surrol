def transfer_block():
    if not active():
        return
    q0 = robo.state(0)
    q1 = robo.state(1)
    if q0.grasp_point is None or q1.grasp_point is None:
        print('Missing public grasp geometry')
        return
    g = list(q1.grasp_point)
    high = min(g[2] + 3.0*u, ceiling - 0.02*u)
    carry_y = -0.5*u
    predicted = [q0.grasp_point[0],
                 q0.grasp_point[1] + carry_y - g[1],
                 q0.grasp_point[2] + high - g[2]]
    receiver_hover = [predicted[0], max(0.0, predicted[1]),
                      min(ceiling, predicted[2] + 1.0*u)]
    donor_hover = [g[0], g[1], min(ceiling, g[2] + 1.2*u)]
    both = robo.move_to_both(receiver_hover, 1.0, donor_hover, 1.0,
                             target_angle0=aligned_yaw(q0),
                             target_angle1=aligned_yaw(q1),
                             step_clip=u, tol=0.06*u,
                             max_steps=min(12, q0.steps_left))
    report('parallel approach')
    if not active():
        return
    if not both.second.reached:
        r = travel(donor_hover, 1.0, 1, 1.0, 0.04, 4)
        if not arrived(r):
            return

    # A failed pickup gets at most one observation-based retry.
    picked = False
    for attempt in range(2):
        if not active():
            return
        if attempt > 0:
            if robo.state().steps_left < 25:
                break
            q1 = robo.state(1)
            if q1.grasp_point is None:
                break
            g = list(q1.grasp_point)
            high = min(g[2] + 3.0*u, ceiling - 0.02*u)
            h = [g[0], g[1], min(ceiling, g[2] + 1.0*u)]
            r = travel(h, 1.0, 1, 1.0, 0.04, 5,
                       yaw=aligned_yaw(q1))
            if not arrived(r):
                break
        r = travel(g, 1.0, 1, 0.5, 0.02, 6)
        if not active():
            return
        if not arrived(r):
            r = travel(g, 1.0, 1, 0.3, 0.02, 2)
            if not arrived(r):
                break
        jaws(True, 1, 3)
        r = travel([g[0], g[1], high], -1.0, 1, 0.7, 0.04, 7)
        report('pickup lift')
        if not active():
            return
        if robo.state(1).holding:
            picked = True
            break
    if not picked:
        print('Pickup not secured; refusing an empty transport')
        return

    r = travel([g[0], carry_y, high], -1.0, 1, 0.7, 0.05, 10,
               reserve=17)
    report('carry to handoff')
    if not active():
        return
    if not robo.state(1).holding:
        return
    # Recompute after carry: the bar can slide inside the donor jaws.
    q0 = robo.state(0)
    hand = list(q0.grasp_point)
    hover = [hand[0], hand[1], min(ceiling, hand[2] + 1.0*u)]
    r = travel(hover, 1.0, 0, 1.0, 0.04, 5,
               yaw=aligned_yaw(q0), reserve=13)
    if not active():
        return
    if not arrived(r):
        print('Receiver hover not reached')
        return
    hand = list(robo.state(0).grasp_point)
    r = travel(hand, 1.0, 0, 0.4, 0.02, 5, reserve=10)
    if not active():
        return
    if not arrived(r):
        return
    grip = jaws(True, 0, 3)
    if not active():
        return
    if grip is not None and not grip.jaws_blocked:
        # Keep the donor closed while correcting a missed receiving grasp.
        q0 = robo.state(0)
        r = travel(q0.grasp_point, 1.0, 0, 0.3, 0.02, 2,
                   reserve=10)
        if not arrived(r):
            return
        jaws(True, 0, 3)
    jaws(False, 1, 2)
    if not active():
        return
    # Separate vertically BEFORE any receiver lateral motion.
    q1 = robo.state(1)
    retreat = [q1.tip_pos[0], q1.tip_pos[1], ceiling]
    r = travel(retreat, 1.0, 1, 1.0, 0.06, 3, reserve=7)
    if not active():
        return
    if not robo.state(0).holding:
        jaws(True, 0, 2)
    report('handoff and upward retreat')
    if not active() or not robo.state(0).holding:
        return

    q0 = robo.state(0)
    dest = q0.place_point
    if dest is None:
        dest = q0.desired_goal
    # place_point is a grasp-link target; compensate measured grip offset.
    target = [dest[0] + q0.tip_pos[0] - q0.grasp_point[0],
              dest[1] + q0.tip_pos[1] - q0.grasp_point[1],
              q0.tip_pos[2]]
    r = travel(target, -1.0, 0, 0.7, 0.05, 12, reserve=6)
    if not active():
        return
    q0 = robo.state(0)
    if not q0.holding:
        return
    # This task tracks the block base. Correct appreciable lateral slip
    # using its public pose, without descending onto the destination peg.
    if q0.object_pos is not None:
        dx = q0.desired_goal[0] - q0.object_pos[0]
        dy = q0.desired_goal[1] - q0.object_pos[1]
        if math.hypot(dx, dy) > 0.20*u and q0.steps_left > 6:
            target = [q0.tip_pos[0] + dx, q0.tip_pos[1] + dy,
                      q0.tip_pos[2]]
            travel(target, -1.0, 0, 0.4, 0.04, 4, reserve=6)
    report('above destination')
    jaws(False, 0, 6)
    # Settling consumes actions only if native success has not fired.
    if active():
        jaws(False, 0, min(4, robo.state().steps_left))
    report('released')

transfer_block()
report('final native result')