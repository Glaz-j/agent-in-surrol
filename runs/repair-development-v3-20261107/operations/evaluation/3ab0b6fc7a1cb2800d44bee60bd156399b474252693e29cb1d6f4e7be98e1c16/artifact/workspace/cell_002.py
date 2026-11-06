def transfer_block():
    s0 = robo.state(0)
    s1 = robo.state(1)
    u = 0.01*s0.world_scale
    ceiling = 0.745*s0.world_scale
    g0 = list(s0.grasp_point)
    g1 = list(s1.grasp_point)
    mid_y = -0.5*u
    receiver_y = max(0.0, min(4.8*u, mid_y + g0[1] - g1[1]))
    hover0 = [g0[0], receiver_y, ceiling]
    hover1 = [g1[0], g1[1], min(g1[2]+2.0*u, ceiling)]
    if not active():
        return
    pair = robo.move_to_both(hover0, 1.0, hover1, 1.0,
                            target_angle0=s0.object_yaw+math.pi,
                            target_angle1=s1.object_yaw,
                            step_clip=u, max_steps=min(8, s0.steps_left))
    print('approach', pair.first.reached, pair.second.reached)
    if not active():
        return
    if not pair.second.reached:
        correction = travel(hover1, 1.0, 1, u, 3, robo.state(1).object_yaw)
        if correction is None or not correction.reached:
            return
    high = pickup(u, ceiling)
    if high is None or not active():
        return
    if not robo.state(1).holding:
        # No handoff is attempted with an empty donor. One retry only,
        # while enough steps remain for the actual transfer and release.
        if robo.state().steps_left < 29:
            print('pickup failed; insufficient transfer budget')
            return
        q = robo.state(1)
        retry_hover = [q.grasp_point[0], q.grasp_point[1], q.grasp_point[2]+0.8*u]
        retry = travel(retry_hover, 1.0, 1, u, 4, q.object_yaw)
        if retry is None or not retry.reached or not active():
            return
        high = pickup(u, ceiling)
        if high is None or not active() or not robo.state(1).holding:
            print('pickup retry did not establish holding')
            return
    q = robo.state(1)
    carry = travel([q.tip_pos[0], mid_y, high], -1.0, 1, 0.7*u, 8)
    if carry is None or not active():
        return
    if not carry.reached or not robo.state(1).holding:
        print('midline carry incomplete')
        return
    # Re-read the receiving link after transport; do not trust reset offsets.
    q = robo.state(0)
    handoff = list(q.grasp_point)
    above = travel([handoff[0], handoff[1], ceiling], 1.0, 0, u, 4,
                   q.object_yaw+math.pi)
    if above is None or not above.reached or not active():
        return
    q = robo.state(0)
    handoff = list(q.grasp_point)
    # Correct lateral drift at hover height, not at object height.
    if math.hypot(q.tip_pos[0]-handoff[0], q.tip_pos[1]-handoff[1]) > 0.02*u:
        above = travel([handoff[0], handoff[1], ceiling], 1.0, 0, u, 2)
        if above is None or not above.reached or not active():
            return
    insertion = travel(handoff, 1.0, 0, 0.4*u, 4)
    if insertion is None or not insertion.reached or not active():
        return
    jaw(True, 0, 3)
    if not active():
        return
    # New jaws close before the original donor opens.
    jaw(False, 1, 2)
    if not active():
        return
    donor = robo.state(1)
    retreat = travel([donor.tip_pos[0], donor.tip_pos[1], ceiling], 1.0, 1, u, 3)
    if retreat is None or not active():
        return
    q = robo.state(0)
    print('handoff', q.holding, q.steps_left)
    if not q.holding:
        # A short vertical lift can complete activation, without lateral drag.
        if q.jaw_opening <= 0.02 or q.steps_left < 7:
            return
        travel([q.tip_pos[0], q.tip_pos[1], min(ceiling, q.tip_pos[2]+0.4*u)],
               -1.0, 0, 0.4*u, 2)
        if not active() or not robo.state(0).holding:
            return
    if not retreat.reached:
        print('donor retreat incomplete')
        return
    q = robo.state(0)
    dest = q.place_point
    if dest is None:
        dest = q.desired_goal
    if q.steps_left < 3:
        return
    delivery = travel([dest[0], dest[1], q.tip_pos[2]], -1.0, 0, 0.7*u,
                      min(10, q.steps_left-2))
    if delivery is None or not active():
        return
    q = robo.state(0)
    if not delivery.reached or not q.holding:
        print('delivery incomplete', delivery.reached, q.holding)
        return
    # Correct any observed placement-target drift while retaining carry height.
    dest = q.place_point
    if dest is not None and q.steps_left >= 4:
        if math.hypot(q.tip_pos[0]-dest[0], q.tip_pos[1]-dest[1]) > 0.04*u:
            adjustment = travel([dest[0], dest[1], q.tip_pos[2]], -1.0, 0,
                                0.5*u, min(2, q.steps_left-2))
            if adjustment is None or not adjustment.reached or not active():
                return
    jaw(False, 0, 6)

transfer_block()
q = robo.state()
print('native result', q.success, 'steps', q.step, 'remaining', q.steps_left, 'distance', q.goal_dist)
