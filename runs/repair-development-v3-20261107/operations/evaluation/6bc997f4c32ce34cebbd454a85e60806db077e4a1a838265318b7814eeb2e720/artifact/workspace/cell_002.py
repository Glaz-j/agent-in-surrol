def regrasp_policy():
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    if a.grasp_point is None or b.grasp_point is None:
        print('No public handoff geometry; no motion issued')
        return
    u = 0.01 * a.world_scale
    pitch = -math.pi / 6
    donor_target = list(a.grasp_point)
    receiver_hover = list(b.grasp_point)
    receiver_hover[2] += 0.16 * u
    pair = robo.move_to_both(donor_target, -1.0, receiver_hover, 1.0,
                             target_angle0=pitch, target_angle1=pitch,
                             step_clip=0.5 * u,
                             max_steps=min(15, a.steps_left))
    print('handoff travel', pair.first.reached, pair.second.reached)
    if not active():
        return
    if not pair.first.reached:
        correction = travel(donor_target, -1.0, 0, 3)
        if not active():
            return
        if correction is None or not correction.reached:
            print('Donor did not reach handoff; retaining donor grip')
            return

    # These public grasp points already include the task's approach offset.
    b = robo.state(1)
    if b.grasp_point is None:
        return
    contact = list(b.grasp_point)
    hover = list(contact)
    hover[2] += 0.16 * u
    approach = travel(hover, 1.0, 1, 3, pitch)
    if not active():
        return
    if approach is None or not approach.reached:
        print('Receiving hover not reached; retaining donor grip')
        return
    descent = travel(contact, 1.0, 1, 3, pitch)
    if not active():
        return
    if descent is None or not descent.reached:
        print('Receiving contact not reached; retaining donor grip')
        return
    if robo.state(1).steps_left < 12:
        print('Insufficient budget for controlled transfer and clearance')
        return
    jaw(True, 1, 4)
    if not active():
        return
    # A receiver need not report holding until the donor releases.
    jaw(False, 0, 2)
    if not active():
        return
    retreat = list(robo.state(0).tip_pos)
    retreat[0] -= 2.0 * u
    clearance = travel(retreat, 1.0, 0, 6)
    if not active():
        return
    if clearance is None or not clearance.reached:
        print('Donor clearance incomplete; stopping before transport')
        return
    b = robo.state(1)
    print('transfer verification', b.holding, b.goal_dist)
    if not b.holding:
        print('Transfer not confirmed; not transporting an empty tool')
        return

    # Keep the receiver closed: the successful parent reaches the goal held.
    for attempt in range(2):
        if not active():
            return
        b = robo.state(1)
        if not b.holding:
            print('Receiver lost holding; stopping transport')
            return
        target = b.place_point
        if target is None:
            target = [b.tip_pos[i] + b.desired_goal[i] - b.achieved_goal[i]
                      for i in range(3)]
        delivery = travel(target, -1.0, 1, 12)
        if not active():
            return
        if delivery is None:
            return
        if not delivery.reached and delivery.steps_used < delivery.max_steps:
            print('Delivery stalled; no repeated motion into the same limit')
            return

regrasp_policy()
final_state = robo.state(1)
print('native result', final_state.success, 'goal distance', final_state.goal_dist,
      'steps left', final_state.steps_left, 'receiver holding', final_state.holding)