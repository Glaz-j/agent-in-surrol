def transfer_block():
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    donor_y = -0.5*u
    predicted_y = a.grasp_point[1] + donor_y - b.grasp_point[1]
    receiver_hover = [a.grasp_point[0], max(0.1*u, predicted_y), ceiling]
    high = None
    acquired = False

    for pickup_attempt in range(2):
        if not active():
            return
        b = robo.state(1)
        g = list(b.grasp_point)
        high = min(ceiling - 0.2*u, g[2] + 3.0*u)
        source_hover = [g[0], g[1], g[2] + 1.0*u]
        if pickup_attempt == 0:
            paired(receiver_hover, 1.0, source_hover, 1.0, u,
                   a.object_yaw + math.pi, b.object_yaw)
        else:
            jaw(1, False, 2)
            travel(1, source_hover, 1.0, u, yaw=b.object_yaw)
        if not active():
            return
        # Re-read the grasp link after approach; translation changes are not memorized.
        g = list(robo.state(1).grasp_point)
        high = min(ceiling - 0.2*u, g[2] + 3.0*u)
        descent = travel(1, g, 1.0, 0.5*u, allowance=8)
        if not active():
            return
        if not grasp_arrived(1, g, descent):
            if pickup_attempt == 0 and robo.state().steps_left > 27:
                continue
            return
        jaw(1, True, 3)
        travel(1, [g[0], g[1], high], -1.0, 0.7*u, allowance=8,
               tolerance=0.03*u)
        if not active():
            return
        acquired = robo.state(1).holding
        print('pickup', robo.state().step, acquired)
        if acquired:
            break
        if robo.state().steps_left < 27:
            return
    if not acquired:
        return

    # The receiver travels above the predicted live grasp point while the donor carries.
    a = robo.state(0)
    b = robo.state(1)
    carry = [b.tip_pos[0], donor_y, high]
    prediction = [a.grasp_point[0],
                  a.grasp_point[1] + donor_y - b.tip_pos[1], ceiling]
    paired(prediction, 1.0, carry, -1.0, 0.7*u,
           a.object_yaw + math.pi, None)
    if not active():
        return
    if not robo.state(1).holding:
        return

    # Slip during transport invalidates the predicted handoff; correct above the bar.
    a = robo.state(0)
    handoff = list(a.grasp_point)
    hover = [handoff[0], handoff[1], ceiling]
    correction = travel(0, hover, 1.0, u, allowance=6,
                        yaw=a.object_yaw + math.pi)
    if not active():
        return
    if correction is None or not correction.reached:
        return
    handoff = list(robo.state(0).grasp_point)
    descent = travel(0, handoff, 1.0, 0.4*u, allowance=6)
    if not active():
        return
    if not grasp_arrived(0, handoff, descent):
        return
    jaw(0, True, 3)
    # Never release the donor before closing the receiving jaw.
    if active() and robo.state(0).jaw_opening < 0.025:
        jaw(0, False, 1)
        live = list(robo.state(0).grasp_point)
        travel(0, [live[0], live[1], ceiling], 1.0, u, allowance=4)
        travel(0, list(robo.state(0).grasp_point), 1.0, 0.4*u, allowance=4)
        jaw(0, True, 3)
    jaw(1, False, 2)
    if not active():
        return
    b = robo.state(1)
    travel(1, [b.tip_pos[0], b.tip_pos[1], ceiling], 1.0, u, allowance=4)
    if not active():
        return
    if not robo.state(0).holding:
        # One observed-geometry recovery, rather than transporting an empty jaw.
        if robo.state().steps_left >= 12:
            jaw(0, False, 1)
            live = list(robo.state(0).grasp_point)
            travel(0, [live[0], live[1], min(ceiling, live[2]+u)],
                   1.0, u, allowance=4, yaw=robo.state(0).object_yaw+math.pi)
            live = list(robo.state(0).grasp_point)
            recovery = travel(0, live, 1.0, 0.4*u, allowance=4)
            if active() and grasp_arrived(0, live, recovery):
                jaw(0, True, 3)
                travel(0, [live[0], live[1], min(ceiling, live[2]+u)],
                       -1.0, 0.7*u, allowance=4)
        if not active() or not robo.state(0).holding:
            return
    print('handoff', robo.state().step, robo.state(0).holding)

    a = robo.state(0)
    destination = a.place_point if a.place_point is not None else a.desired_goal
    delivery = [destination[0], destination[1], a.tip_pos[2]]
    arrival = travel(0, delivery, -1.0, 0.7*u, allowance=10)
    if not active():
        return
    if arrival is not None and arrival.reached:
        # Keep transport height: the block must settle onto, not be pushed into, its peg.
        jaw(0, False, 6)
        if active():
            jaw(0, False, min(6, robo.state().steps_left))
    print('completion', robo.state().step, robo.state().success)

transfer_block()
print('native_result', robo.state().success, 'steps', robo.state().step,
      'remaining', robo.state().steps_left)
