def transfer_needle():
    if not running():
        return
    a = robo.state(0)
    b = robo.state(1)
    if a.grasp_point is None or b.grasp_point is None:
        print('No needle grasp geometry available')
        return
    scale = a.world_scale
    receiver_offset = 0.0008 * scale
    clearance = 0.16 * u
    midpoint_y = 0.5 * (a.grasp_point[1] + b.grasp_point[1])
    donor = list(a.grasp_point)
    receiver = list(b.grasp_point)
    donor[1] -= midpoint_y
    receiver[1] -= midpoint_y
    receiver[0] += receiver_offset
    receiver[2] += clearance

    print('Concurrent midline travel and pitch alignment')
    travel = move_pair(donor, receiver, 15)
    if travel is None or not running():
        return
    if not travel.first.reached or not travel.second.reached:
        travel = move_pair(donor, receiver, 4, False)
        if travel is None or not running():
            return
        if not travel.first.reached or not travel.second.reached:
            print('Handoff travel did not converge; retaining donor grip')
            return

    print('Receiver hover corrected from live needle geometry')
    current = robo.state(1)
    if current.grasp_point is None:
        return
    contact = list(current.grasp_point)
    contact[0] += receiver_offset
    hover = list(contact)
    hover[2] += clearance
    approach = move_arm(hover, 1.0, 1, 5, -math.pi/6)
    if approach is None or not running():
        return
    if not approach.reached:
        approach = move_arm(hover, 1.0, 1, 3)
        if approach is None or not approach.reached or not running():
            print('Receiver hover incomplete; retaining donor grip')
            return
    descent = move_arm(contact, 1.0, 1, 3)
    if descent is None or not running():
        return
    if not descent.reached:
        descent = move_arm(contact, 1.0, 1, 2)
        if descent is None or not descent.reached or not running():
            print('Receiver descent incomplete; retaining donor grip')
            return
    if robo.state(0).steps_left < 12:
        print('Insufficient remaining budget for a controlled transfer')
        return

    print('Close receiver before opening donor')
    jaw_command(True, 1, 4)
    if not running():
        return
    jaw_command(False, 0, 2)
    if not running():
        return
    retreat = list(robo.state(0).tip_pos)
    retreat[0] -= 0.02 * scale
    print('Donor retreat along negative x only')
    move_arm(retreat, 1.0, 0, 6)
    if not running():
        return

    received = robo.state(1)
    if not received.holding:
        print('Checking delayed attachment with a small vertical lift')
        engage = list(received.tip_pos)
        engage[2] += 0.6 * u
        move_arm(engage, -1.0, 1, 3)
        if not running():
            return
        received = robo.state(1)
    if not received.holding:
        print('Receiver attachment not established; no blind transport')
        return

    print('Receiver transport to current placement target')
    target = received.place_point
    if target is None:
        target = received.desired_goal
    delivery = move_arm(target, -1.0, 1, min(16, received.steps_left))
    if delivery is None or not running():
        return
    measured = robo.state(1)
    if measured.holding:
        correction = [measured.tip_pos[i] + measured.desired_goal[i] - measured.achieved_goal[i] for i in range(3)]
        print('Correct residual tracked-point error', measured.goal_dist)
        move_arm(correction, -1.0, 1, min(6, measured.steps_left))

transfer_needle()
result = robo.state(1)
print('Native outcome:', result.success, 'holding:', result.holding,
      'goal distance:', result.goal_dist, 'steps remaining:', result.steps_left)
