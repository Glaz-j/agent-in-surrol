def transfer_block():
    if not active():
        return
    first = robo.state(0)
    second = robo.state(1)
    if first.grasp_point is None or second.grasp_point is None:
        print('Missing public grasp geometry')
        return
    pickup = list(second.grasp_point)
    high = min(pickup[2] + 3.0*u, ceiling)
    waiting = [first.grasp_point[0], 0.32*u, ceiling]
    above = [pickup[0], pickup[1], min(pickup[2] + 2.0*u, ceiling)]
    pair = robo.move_to_both(waiting, 1.0, above, 1.0,
                             target_angle0=aligned_yaw(first),
                             target_angle1=aligned_yaw(second),
                             step_clip=u, max_steps=min(8, first.steps_left))
    print('initial hover', pair.first.reached, pair.second.reached)
    if not active():
        return
    if not pair.second.reached:
        result = travel(above, 1.0, 1, u, 3, aligned_yaw(robo.state(1)))
        if result is None or not result.reached:
            print('Source hover incomplete')
            return
    acquired = False
    for attempt in range(2):
        if not active():
            return
        second = robo.state(1)
        if second.grasp_point is None:
            return
        pickup = list(second.grasp_point)
        high = min(pickup[2] + 3.0*u, ceiling)
        yaw = aligned_yaw(second)
        if attempt == 1:
            jaw(False, 1, 1)
            above = [pickup[0], pickup[1], min(pickup[2] + 0.8*u, ceiling)]
            result = travel(above, 1.0, 1, u, 5, yaw)
            if result is None or not result.reached:
                return
            second = robo.state(1)
            if second.grasp_point is None:
                return
            pickup = list(second.grasp_point)
            high = min(pickup[2] + 3.0*u, ceiling)
            yaw = aligned_yaw(second)
        if not exact_approach(pickup, 1, yaw, 6):
            print('Source descent incomplete; not closing remotely')
            return
        jaw(True, 1, 3)
        result = travel([pickup[0], pickup[1], high], -1.0, 1, 0.7*u, 6)
        if not active():
            return
        acquired = robo.state(1).holding
        print('source lifted', acquired, robo.state(0).steps_left)
        if acquired:
            break
        if attempt == 1 or robo.state(0).steps_left < 31:
            print('No verified source grasp; insufficient retry budget')
            return
    if not acquired or not active():
        return
    donor = robo.state(1)
    carry = [donor.tip_pos[0], -0.5*u, high]
    result = travel(carry, -1.0, 1, 0.7*u, 9)
    if not active():
        return
    if result is None or not result.reached or not robo.state(1).holding:
        print('Midline carry not verified')
        return
    receiver = robo.state(0)
    if receiver.grasp_point is None:
        return
    handoff = list(receiver.grasp_point)
    hover = [handoff[0], handoff[1], ceiling]
    result = travel(hover, 1.0, 0, u, 5, aligned_yaw(receiver))
    if result is None or not result.reached or not active():
        return
    if not robo.state(1).holding:
        print('Donor lost attachment before handoff')
        return
    receiver = robo.state(0)
    handoff = list(receiver.grasp_point)
    # A fresh reading accounts for motion within the donor's grasp.
    # Correct laterally only while the receiving jaws remain above the bar.
    lateral_error = math.hypot(handoff[0] - receiver.tip_pos[0], handoff[1] - receiver.tip_pos[1])
    if lateral_error > 0.04*u:
        result = travel([handoff[0], handoff[1], ceiling], 1.0, 0, u, 2, aligned_yaw(receiver))
        if result is None or not result.reached:
            return
    result = travel(handoff, 1.0, 0, 0.4*u, 5)
    if result is None or not result.reached or not active():
        print('Receiving approach incomplete')
        return
    jaw(True, 0, 3)
    jaw(False, 1, 2)
    if not active():
        return
    if not robo.state(0).holding and robo.state(0).steps_left >= 12:
        jaw(True, 0, 2)
    if not active():
        return
    if not robo.state(0).holding:
        print('Handoff attachment not verified')
        return
    donor = robo.state(1)
    result = travel([donor.tip_pos[0], donor.tip_pos[1], ceiling], 1.0, 1, u, 3)
    if not active():
        return
    if result is None or not result.reached:
        print('Donor upward clearance incomplete')
        return
    receiver = robo.state(0)
    if not receiver.holding:
        return
    destination = receiver.place_point
    if destination is None:
        destination = receiver.desired_goal
    delivery = [destination[0], destination[1], receiver.tip_pos[2]]
    allowance = receiver.steps_left - 6
    if allowance < 1:
        print('Insufficient delivery and settling budget')
        return
    result = travel(delivery, -1.0, 0, 0.7*u, min(10, allowance))
    if not active():
        return
    if result is not None and not result.reached and robo.state(0).steps_left > 6:
        result = travel(delivery, -1.0, 0, 0.7*u, robo.state(0).steps_left - 6)
    if not active():
        return
    if result is None or not result.reached or not robo.state(0).holding:
        print('Delivery not verified; avoiding off-target release')
        return
    # The fixture requires a release at carry height, not a descent onto its peg.
    jaw(False, 0, 6)
    if active():
        jaw(False, 0, min(4, robo.state(0).steps_left))

transfer_block()
final_state = robo.state(0)
print('native result', final_state.success, 'distance', final_state.goal_dist,
      'steps', final_state.step, 'remaining', final_state.steps_left)
