def transfer_block():
    if not active():
        return
    left = robo.state(0)
    right = robo.state(1)
    if left.grasp_point is None or right.grasp_point is None:
        print('missing grasp geometry')
        return
    unit = 0.01 * right.world_scale
    ceiling = 0.745 * right.world_scale
    original = list(right.grasp_point)
    middle_y = -0.5 * unit
    predicted_y = left.grasp_point[1] + middle_y - original[1]
    predicted_y = min(0.05 * right.world_scale, max(0.0, predicted_y))
    receiver_hover = [left.grasp_point[0], predicted_y, ceiling]
    donor_hover = [original[0], original[1], min(original[2] + 2.0 * unit, ceiling)]
    angle0 = equivalent_yaw(left.object_yaw, left.tip_euler[2])
    angle1 = equivalent_yaw(right.object_yaw, right.tip_euler[2])
    pair = robo.move_to_both(receiver_hover, 1.0, donor_hover, 1.0,
                            target_angle0=angle0, target_angle1=angle1,
                            step_clip=unit,
                            max_steps=min(10, left.steps_left))
    print('initial approaches', pair.first.reached, pair.second.reached)
    if not active():
        return
    if not pair.second.reached:
        correction = travel(donor_hover, 1.0, 1, unit, 3)
        if correction is None or not correction.reached:
            print('donor hover unreachable')
            return
    acquired = source_grasp(unit, ceiling)
    if not active():
        return
    if not acquired:
        remaining = robo.state(0).steps_left
        if remaining < 34:
            print('source grasp failed; insufficient budget for a complete retry', remaining)
            return
        q = robo.state(1)
        contact = list(q.grasp_point)
        retry_hover = [contact[0], contact[1], min(contact[2] + 0.8 * unit, ceiling)]
        angle = equivalent_yaw(q.object_yaw, q.tip_euler[2])
        travel(retry_hover, 1.0, 1, 0.8 * unit, 5, angle)
        acquired = source_grasp(unit, ceiling)
        if not acquired or not active():
            print('source retry did not establish ownership')
            return
    donor = robo.state(1)
    carry_height = donor.tip_pos[2]
    carried = travel([donor.tip_pos[0], middle_y, carry_height], -1.0,
                     1, 0.7 * unit, 9)
    if not active():
        return
    if not robo.state(1).holding:
        print('donor lost ownership during carry')
        return
    if carried is None or not carried.reached:
        print('midline carry incomplete')
        return
    receiver = robo.state(0)
    handoff = list(receiver.grasp_point)
    angle = equivalent_yaw(receiver.object_yaw, receiver.tip_euler[2])
    aligned = travel([handoff[0], handoff[1], ceiling], 1.0,
                     0, unit, 5, angle)
    if not active():
        return
    if aligned is None or not aligned.reached or not robo.state(1).holding:
        print('handoff hover incomplete')
        return
    handoff = list(robo.state(0).grasp_point)
    inserted = travel(handoff, 1.0, 0, 0.4 * unit, 5)
    if not active():
        return
    if inserted is None or not inserted.reached or not robo.state(1).holding:
        print('handoff insertion incomplete')
        return
    jaws(True, 0, 3)
    jaws(False, 1, 2)
    if not active():
        return
    donor = robo.state(1)
    retreat = travel([donor.tip_pos[0], donor.tip_pos[1], ceiling], 1.0,
                     1, unit, 3)
    if not active():
        return
    receiver = robo.state(0)
    print('handoff ownership', receiver.holding, receiver.steps_left)
    if not receiver.holding:
        print('handoff did not establish receiver ownership')
        return
    if retreat is None or not retreat.reached:
        print('donor retreat incomplete')
        return
    destination = receiver.place_point
    if destination is None:
        destination = receiver.desired_goal
    delivery = [destination[0], destination[1], receiver.tip_pos[2]]
    allowance = max(1, receiver.steps_left - 5)
    arrived = travel(delivery, -1.0, 0, 0.7 * unit, allowance)
    if not active():
        return
    if arrived is None or not arrived.reached or not robo.state(0).holding:
        print('delivery incomplete; no unverified release')
        return
    jaws(False, 0, 6)
    if active():
        jaws(False, 0, min(4, robo.state(0).steps_left))

transfer_block()
last = robo.state(0)
print('native result', last.success, last.goal_dist, last.step, last.steps_left)
