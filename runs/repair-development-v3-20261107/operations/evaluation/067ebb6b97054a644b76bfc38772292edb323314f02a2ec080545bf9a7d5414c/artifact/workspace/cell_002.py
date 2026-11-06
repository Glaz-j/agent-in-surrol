def transfer_block():
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    if a.n_arms != 2 or a.grasp_point is None or b.grasp_point is None:
        print('Required bimanual grasp geometry is unavailable')
        return
    scale = a.world_scale
    unit = 0.01 * scale
    ceiling = 0.745 * scale
    pickup = list(b.grasp_point)
    receiver_initial = list(a.grasp_point)
    carry_z = min(pickup[2] + 3.0 * unit, ceiling)
    span_y = receiver_initial[1] - pickup[1]
    carry_y = min(-0.002 * scale, max(-0.008 * scale, -0.5 * span_y))
    predicted_receiver = [receiver_initial[0],
                          receiver_initial[1] + carry_y - pickup[1],
                          receiver_initial[2] + carry_z - pickup[2]]
    receiver_hover = [predicted_receiver[0],
                      max(0.002 * scale, predicted_receiver[1]),
                      min(ceiling, predicted_receiver[2] + 0.043 * scale)]
    donor_hover = [pickup[0], pickup[1], min(ceiling, pickup[2] + 2.0 * unit)]
    yaw0 = aligned_yaw(a)
    yaw1 = aligned_yaw(b)
    print('Parallel approach; pickup and carry height', pickup, carry_z)
    pair = robo.move_to_both(receiver_hover, 1.0, donor_hover, 1.0,
                             target_angle0=yaw0, target_angle1=yaw1,
                             step_clip=unit,
                             max_steps=min(10, a.steps_left))
    if not active():
        return
    if not pair.second.reached:
        print('Donor hover incomplete')
        return
    result = travel(pickup, 1.0, 1, 0.5 * unit, 7)
    if not active() or not arrived(result):
        return
    jaws(True, 1, 3)
    if not active():
        return
    result = travel([pickup[0], pickup[1], carry_z], -1.0, 1,
                    0.7 * unit, 7)
    if not active():
        return
    if not arrived(result) or not robo.state(1).holding:
        print('Pickup did not establish a lifted grasp')
        return
    print('Donor carrying to handoff')
    result = travel([pickup[0], carry_y, carry_z], -1.0, 1,
                    0.7 * unit, 9)
    if not active():
        return
    if not arrived(result) or not robo.state(1).holding:
        print('Donor carry incomplete or grasp lost')
        return

    # The bar may have shifted within the donor jaws: use its live grasp link.
    a = robo.state(0)
    if a.grasp_point is None:
        return
    handoff = list(a.grasp_point)
    hover_z = min(ceiling, handoff[2] + 0.043 * scale)
    print('Live receiving grasp', handoff)
    result = travel([handoff[0], handoff[1], hover_z], 1.0, 0,
                    unit, 5, yaw=aligned_yaw(a))
    if not active() or not arrived(result):
        return
    # No lateral insertion at object height: the final approach is vertical.
    result = travel(handoff, 1.0, 0, 0.4 * unit, 6)
    if not active() or not arrived(result):
        return
    if not robo.state(1).holding:
        print('Object lost before receiver closure')
        return
    jaws(True, 0, 3)
    if not active():
        return
    jaws(False, 1, 2)
    if not active():
        return

    # Keep the new jaw closed while the donor moves strictly upward.
    a = robo.state(0)
    b = robo.state(1)
    retreat = [b.tip_pos[0], b.tip_pos[1], ceiling]
    pair = robo.move_to_both(list(a.tip_pos), -1.0, retreat, 1.0,
                             step_clip=unit,
                             max_steps=min(3, a.steps_left))
    if not active():
        return
    a = robo.state(0)
    if not a.holding:
        print('Receiver did not acquire the object')
        return
    if not pair.second.reached:
        print('Donor retreat incomplete')
        return
    destination = a.place_point
    if destination is None:
        destination = a.desired_goal
    print('Receiver delivery', destination, 'remaining', a.steps_left)
    result = travel([destination[0], destination[1], a.tip_pos[2]],
                    -1.0, 0, 0.7 * unit, 12, reserve=6)
    if not active():
        return
    if not arrived(result) or not robo.state(0).holding:
        print('Delivery incomplete; not releasing away from target')
        return
    # The goal is a peg: release from carry height rather than descending.
    jaws(False, 0, 6)
    if active():
        jaws(False, 0, min(3, robo.state(0).steps_left))
