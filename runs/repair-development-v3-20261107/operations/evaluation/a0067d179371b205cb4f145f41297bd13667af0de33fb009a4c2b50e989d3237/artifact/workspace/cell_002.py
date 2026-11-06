def transfer_block():
    if not active():
        return
    s0 = robo.state(0)
    s1 = robo.state(1)
    if s0.n_arms != 2 or s0.grasp_point is None or s1.grasp_point is None:
        print('Expected a bimanual block-transfer scene')
        return
    scale = s0.world_scale
    unit = 0.01 * scale
    ceiling = 0.745 * scale
    g1 = list(s1.grasp_point)
    carry_z = min(g1[2] + 3.0 * unit, ceiling)
    donor_y = -0.5 * unit
    predicted_y = s0.grasp_point[1] + donor_y - g1[1]
    hover0 = [s0.grasp_point[0], max(0.2 * unit, predicted_y), ceiling]
    hover1 = [g1[0], g1[1], min(g1[2] + 2.0 * unit, ceiling)]
    pair = robo.move_to_both(hover0, 1.0, hover1, 1.0,
                            target_angle0=aligned_yaw(s0),
                            target_angle1=aligned_yaw(s1),
                            step_clip=unit,
                            max_steps=min(10, s0.steps_left))
    print('initial hover', pair.first.reached, pair.second.reached)
    if not active():
        return
    if not pair.second.reached:
        if not arrived(motion(hover1, 1.0, 1, unit, 3)):
            print('Source hover not reached')
            return

    # Refresh the source link after the empty-handed traversal.
    s1 = robo.state(1)
    g1 = list(s1.grasp_point)
    carry_z = min(g1[2] + 3.0 * unit, ceiling)
    angle1 = aligned_yaw(s1)
    descent = motion(g1, 1.0, 1, 0.5 * unit, 6, angle1)
    if not arrived(descent):
        print('Source contact position not reached')
        return
    if not active():
        return
    live = robo.state(1)
    fresh = list(live.grasp_point)
    shift = math.sqrt(sum([(fresh[i] - live.tip_pos[i]) ** 2 for i in range(3)]))
    if shift > 0.025 * unit:
        g1 = fresh
        carry_z = min(g1[2] + 3.0 * unit, ceiling)
        if not arrived(motion(g1, 1.0, 1, 0.4 * unit, 3)):
            return
    jaws(True, 1, 4)
    if not active():
        return
    lift = motion([g1[0], g1[1], carry_z], -1.0, 1, 0.7 * unit, 6)
    if not active():
        return
    print('source lift', robo.state(1).holding)

    # An empty lifted tool is not a successful grasp. Retry only once,
    # while retaining enough time for the actual bimanual transfer.
    if not robo.state(1).holding:
        if robo.state(0).steps_left < 29:
            print('Source grasp failed; insufficient transfer-and-retry budget')
            return
        s1 = robo.state(1)
        g1 = list(s1.grasp_point)
        carry_z = min(g1[2] + 3.0 * unit, ceiling)
        lateral = math.hypot(g1[0] - s1.tip_pos[0], g1[1] - s1.tip_pos[1])
        angle1 = aligned_yaw(s1)
        if lateral > 0.3 * unit:
            above = [g1[0], g1[1], max(s1.tip_pos[2], carry_z)]
            above[2] = min(above[2], ceiling)
            if not arrived(motion(above, 1.0, 1, unit, 3, angle1)):
                return
        # Opening is commanded throughout the descent. No below-link offset.
        if not arrived(motion(g1, 1.0, 1, 0.5 * unit, 7, angle1)):
            return
        jaws(True, 1, 3)
        if not active():
            return
        lift = motion([g1[0], g1[1], carry_z], -1.0, 1, 0.8 * unit, 5)
        if not active():
            return
        if not robo.state(1).holding:
            print('Source retry did not establish holding')
            return
    if not arrived(lift):
        # Continue upward only if the object is actually attached.
        lift = motion([g1[0], g1[1], carry_z], -1.0, 1, 0.7 * unit, 3)
        if not arrived(lift):
            return
    if not active():
        return

    print('carry to handoff')
    carried = motion([g1[0], donor_y, carry_z], -1.0, 1, 0.7 * unit, 9)
    if not active():
        return
    if not arrived(carried) or not robo.state(1).holding:
        print('Donor carry failed')
        return

    # The block can move inside the donor grip; use its current receiver link.
    receiver = robo.state(0)
    handoff = list(receiver.grasp_point)
    if handoff[1] < -0.004 * scale:
        print('Receiver link outside the documented handoff workspace')
        return
    above = [handoff[0], handoff[1], ceiling]
    correction = motion(above, 1.0, 0, unit, 4, aligned_yaw(receiver))
    if not active():
        return
    if not arrived(correction) or not robo.state(1).holding:
        return
    receiver = robo.state(0)
    handoff = list(receiver.grasp_point)
    lateral = math.hypot(handoff[0] - receiver.tip_pos[0], handoff[1] - receiver.tip_pos[1])
    if lateral > 0.04 * unit:
        if not arrived(motion([handoff[0], handoff[1], ceiling], 1.0, 0, unit, 2)):
            return
        handoff = list(robo.state(0).grasp_point)
    if not arrived(motion(handoff, 1.0, 0, 0.4 * unit, 5)):
        return
    if not active() or not robo.state(1).holding:
        return
    jaws(True, 0, 3)
    if not active():
        return
    # Close the receiver first; release the donor only afterwards.
    jaws(False, 1, 1)
    if not active():
        return
    donor = robo.state(1)
    retreat = motion([donor.tip_pos[0], donor.tip_pos[1], ceiling],
                     1.0, 1, unit, 3)
    if not active():
        return
    if not arrived(retreat):
        print('Donor upward clearance not reached')
        return
    if not robo.state(0).holding:
        jaws(True, 0, 1)
        if not active():
            return
    if not robo.state(0).holding:
        print('Receiver did not acquire the block')
        return

    receiver = robo.state(0)
    destination = receiver.place_point
    if destination is None:
        destination = receiver.desired_goal
    target = [destination[0], destination[1], receiver.tip_pos[2]]
    budget = min(12, receiver.steps_left - 2)
    if budget < 1:
        return
    print('deliver from transport height')
    delivery = motion(target, -1.0, 0, 0.7 * unit, budget)
    if not active():
        return
    if not arrived(delivery) or not robo.state(0).holding:
        print('Delivery not confirmed; not releasing at an unverified target')
        return
    # This is a fixture goal: release high, without descending onto the peg.
    jaws(False, 0, 6)

transfer_block()
final_state = robo.state(0)
print('native outcome', final_state.success, final_state.goal_dist,
      final_state.step, final_state.steps_left)
