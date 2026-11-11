def transfer_block():
    if not active():
        return
    current = robo.state()
    if current.grasp_point is None:
        return
    original_grasp = list(current.grasp_point)
    carry_height = original_grasp[2] + 3.5 * unit

    for attempt in range(2):
        if not active():
            return
        current = robo.state()
        if current.holding:
            break
        if attempt > 0 and current.steps_left < 20:
            break
        if current.grasp_point is None:
            return
        original_grasp = list(current.grasp_point)
        carry_height = original_grasp[2] + 3.5 * unit
        angle = grasp_yaw(current)
        hover = [original_grasp[0], original_grasp[1], original_grasp[2] + 1.2 * unit]
        print('approach', attempt, current.steps_left)
        approach = travel(hover, 1.0, unit, 0.06 * unit, 16, angle, reserve=10)
        if not active():
            return
        if approach is None or not approach.reached:
            continue

        current = robo.state()
        if current.grasp_point is None:
            return
        original_grasp = list(current.grasp_point)
        carry_height = original_grasp[2] + 3.5 * unit
        descent = travel(original_grasp, 1.0, 0.3 * unit, 0.02 * unit, 10, angle, reserve=8)
        if not active():
            return
        if descent is None or not descent.reached:
            continue
        jaws(True, 4)
        if not active():
            return
        lift = travel([original_grasp[0], original_grasp[1], carry_height],
                      -1.0, 0.4 * unit, 0.02 * unit, 12, reserve=3)
        if not active():
            return
        current = robo.state()
        print('lift verification', current.step, current.holding)
        if current.holding:
            if lift is not None and not lift.reached:
                lift = travel([original_grasp[0], original_grasp[1], carry_height],
                              -1.0, 0.4 * unit, 0.02 * unit, 4, reserve=3)
            break

    if not active():
        return
    current = robo.state()
    if not current.holding:
        print('No verified grasp; refusing an empty transport')
        return
    if current.tip_pos[2] < carry_height - 0.1 * unit:
        print('Required lift clearance not reached')
        return

    destination = current.place_point
    if destination is None:
        destination = current.desired_goal
    target = [destination[0], destination[1], carry_height]
    print('transport', current.steps_left)
    delivery = travel(target, -1.0, 0.8 * unit, 0.02 * unit, 50, reserve=2)
    if not active():
        return
    if delivery is not None and not delivery.reached:
        delivery = travel(target, -1.0, 0.8 * unit, 0.02 * unit, 50, reserve=1)
    if not active():
        return
    current = robo.state()
    lateral_error = math.hypot(current.tip_pos[0] - target[0], current.tip_pos[1] - target[1])
    if lateral_error <= 0.04 * unit:
        print('release above target', lateral_error)
        jaws(False, 6)
        if active():
            jaws(False, robo.state().steps_left)
    else:
        print('Placement not reached; refusing premature release', lateral_error)

transfer_block()