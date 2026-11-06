def transfer_needle():
    if not active():
        return
    a = robo.state(arm=0)
    b = robo.state(arm=1)
    if a.grasp_point is None or b.grasp_point is None:
        print('No public needle grasp geometry available')
        return

    if not b.holding:
        # Translate the two observed grasp links together to the midline.
        # This retains their separation instead of assuming a scene position.
        g0 = list(a.grasp_point)
        g1 = list(b.grasp_point)
        shift_y = -0.5 * (g0[1] + g1[1])
        donor_target = list(g0)
        donor_target[1] += shift_y
        receiver_hover = list(g1)
        receiver_hover[0] += receiver_offset
        receiver_hover[1] += shift_y
        receiver_hover[2] += 0.16*u
        report('parallel handoff travel')
        travel = move_pair(donor_target, -1.0, receiver_hover, 1.0, 15)
        if not active():
            return
        if travel is None or not travel.first.reached:
            print('Donor handoff travel did not converge; retaining donor grip')
            return

        # Rotation and carrying can move the needle inside the donor's jaws.
        # Reacquire the receiving endpoint before descending vertically.
        b = robo.state(arm=1)
        receive = list(b.grasp_point)
        receive[0] += receiver_offset
        hover = list(receive)
        hover[2] += 0.16*u
        above = move_arm(hover, 1.0, 1, 4, handoff_pitch)
        if not active():
            return
        if above is None or not above.reached:
            print('Receiver hover not reached; retaining donor grip')
            return
        down = move_arm(receive, 1.0, 1, 3, handoff_pitch)
        if not active():
            return
        if down is None or not down.reached:
            print('Receiver descent not reached; retaining donor grip')
            return
        if robo.state().steps_left < 17:
            print('Insufficient remaining budget for controlled handoff and delivery')
            return

        # The receiver closes while the donor still supports the needle.
        grip_arm(True, 1, 4)
        if not active():
            return
        report('receiver closed')
        grip_arm(False, 0, 2)
        if not active():
            return

        # Do not retreat upward or sideways: either sweeps the needle away.
        retreat = list(robo.state(arm=0).tip_pos)
        retreat[0] -= 0.02 * initial0.world_scale
        moved_back = move_arm(retreat, 1.0, 0, 6)
        if not active():
            return
        if moved_back is None or not moved_back.reached:
            print('Donor retreat incomplete')
            return
        report('handoff verified')

        # A closed receiver may require a small vertical lift to activate.
        b = robo.state(arm=1)
        if not b.holding:
            lift = list(b.tip_pos)
            lift[2] += 0.5*u
            move_arm(lift, -1.0, 1, 3)
            if not active():
                return
            if not robo.state(arm=1).holding:
                print('Receiver did not acquire needle; stopping without blind transport')
                return

    b = robo.state(arm=1)
    destination = b.place_point
    if destination is None:
        destination = b.desired_goal
    report('receiver delivery')
    delivery = move_arm(destination, -1.0, 1,
                        min(14, robo.state().steps_left))
    if not active():
        return
    report('delivery measured')

    # Use the tracked point residual, not a memorized tool/object offset.
    # Keep the receiver closed: the native predicate may fire during motion.
    b = robo.state(arm=1)
    if b.holding and b.steps_left > 0:
        corrected = [b.tip_pos[i] + b.desired_goal[i] - b.achieved_goal[i]
                     for i in range(3)]
        move_arm(corrected, -1.0, 1, min(6, b.steps_left))

transfer_needle()
report('final native state')