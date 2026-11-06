def perform_handoff():
    if not active():
        return
    s0 = robo.state(0)
    s1 = robo.state(1)
    if s0.grasp_point is None or s1.grasp_point is None:
        print('No public handoff geometry available')
        return
    u = 0.01 * s0.world_scale
    pitch = -math.pi / 6
    donor_target = list(s0.grasp_point)
    receiver_hover = list(s1.grasp_point)
    receiver_hover[2] += 0.16 * u
    print('Simultaneous handoff travel', donor_target, receiver_hover)
    travel = robo.move_to_both(donor_target, -1.0, receiver_hover, 1.0,
        target_angle0=pitch, target_angle1=pitch,
        step_clip=0.5*u, max_steps=remaining(15))
    print('Travel', travel)
    if not active():
        return
    if not travel.first.reached or not travel.second.reached:
        correction = robo.move_to_both(donor_target, -1.0, receiver_hover, 1.0,
            step_clip=0.5*u, max_steps=remaining(5))
        print('Travel position correction', correction)
        if not active():
            return
        if not correction.first.reached:
            print('Donor did not reach handoff pose; keeping donor closed')
            return
    live = robo.state(1)
    if live.grasp_point is None:
        return
    receiver_target = list(live.grasp_point)
    receiver_hover = list(receiver_target)
    receiver_hover[2] += 0.16*u
    hover = robo.move_to(receiver_hover, 1.0, arm=1,
        target_pitch=pitch, step_clip=0.5*u, max_steps=remaining(3))
    print('Live receiver hover', hover)
    if not active():
        return
    if not hover.reached:
        hover = robo.move_to(receiver_hover, 1.0, arm=1,
            step_clip=0.5*u, max_steps=remaining(3))
        if not active() or not hover.reached:
            return
    descent = robo.move_to(receiver_target, 1.0, arm=1,
        target_pitch=pitch, step_clip=0.5*u, max_steps=remaining(3))
    print('Vertical receiver approach', descent)
    if not active():
        return
    if not descent.reached:
        descent = robo.move_to(receiver_target, 1.0, arm=1,
            step_clip=0.3*u, max_steps=remaining(3))
        if not active() or not descent.reached:
            return
    if robo.state(0).steps_left < 16:
        print('Insufficient remaining budget for controlled transfer and delivery')
        return
    grip = robo.set_gripper(True, arm=1, steps=4)
    print('Receiver closed', grip)
    if not active():
        return
    released = robo.set_gripper(False, arm=0, steps=2)
    print('Donor opened', released)
    if not active():
        return
    retreat_target = list(robo.state(0).tip_pos)
    retreat_target[0] -= 2.0*u
    retreat = robo.move_to(retreat_target, 1.0, arm=0,
        step_clip=0.5*u, max_steps=remaining(6))
    print('Donor -x retreat', retreat)
    if not active():
        return
    if not retreat.reached:
        retreat = robo.move_to(retreat_target, 1.0, arm=0,
            step_clip=0.5*u, max_steps=remaining(3))
        if not active():
            return
        if not retreat.reached:
            print('Donor clearance not confirmed')
            return
    receiver = robo.state(1)
    print('Transfer holding', receiver.holding, 'steps left', receiver.steps_left)
    if not receiver.holding:
        print('Receiver attachment not confirmed; not assuming successful handoff')
        return
    destination = receiver.place_point
    if destination is None:
        destination = receiver.desired_goal
    delivery = robo.move_to(list(destination), -1.0, arm=1,
        step_clip=0.5*u, max_steps=remaining(12))
    print('Delivery', delivery)
    if not active():
        return
    receiver = robo.state(1)
    if receiver.holding and receiver.place_point is not None:
        corrected_target = list(receiver.place_point)
        if not near(receiver.tip_pos, corrected_target, 0.02*u):
            delivery = robo.move_to(corrected_target, -1.0, arm=1,
                step_clip=0.5*u, max_steps=remaining(8))
            print('Live delivery correction', delivery)

perform_handoff()
result = robo.state(1)
print('Native outcome', 'success', result.success, 'holding', result.holding,
      'goal distance', result.goal_dist, 'steps', result.step,
      'steps left', result.steps_left, 'truncated', result.truncated)
