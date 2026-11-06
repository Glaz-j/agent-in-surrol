def run_handoff():
    if not active():
        return
    s0 = robo.state(0)
    s1 = robo.state(1)
    if s0.n_arms != 2 or s0.grasp_point is None or s1.grasp_point is None:
        print('Required bimanual grasp geometry unavailable')
        return
    u = 0.01 * s0.world_scale
    pitch = -math.pi / 6
    p0 = list(s0.grasp_point)
    p1 = list(s1.grasp_point)
    p1[2] += 0.16 * u
    pair = robo.move_to_both(p0, -1.0, p1, 1.0,
                            target_angle0=pitch, target_angle1=pitch,
                            step_clip=0.5 * u,
                            max_steps=min(15, s0.steps_left))
    print('Handoff travel', pair.first.reached, pair.second.reached)
    if not active():
        return
    if not pair.first.reached:
        if robo.state(0).steps_left < 30:
            print('Donor travel incomplete; insufficient handoff reserve')
            return
        correction = motion(p0, -1.0, 0, 4, pitch)
        if not active():
            return
        if correction is None or not correction.reached:
            print('Donor target remains unreachable')
            return

    current = robo.state(1)
    if current.grasp_point is None:
        return
    g1 = list(current.grasp_point)
    hover = list(g1)
    hover[2] += 0.16 * u
    approach = motion(hover, 1.0, 1, 3, pitch)
    if not active():
        return
    if approach is None:
        return
    if not approach.reached:
        approach = motion(hover, 1.0, 1, 3, pitch)
        if not active():
            return
        if approach is None or not approach.reached:
            print('Receiver hover incomplete; preserving donor grip')
            return
    descent = motion(g1, 1.0, 1, 3, pitch)
    if not active():
        return
    if descent is None:
        return
    if not descent.reached:
        descent = motion(g1, 1.0, 1, 2, pitch)
        if not active():
            return
        if descent is None or not descent.reached:
            print('Receiver descent incomplete; preserving donor grip')
            return
    if robo.state(0).steps_left < 18:
        print('Insufficient reserve for controlled handoff and delivery')
        return
    grip = jaws(True, 1, 4)
    print('Receiver closure', grip)
    if not active():
        return
    jaws(False, 0, 2)
    if not active():
        return
    retreat = list(robo.state(0).tip_pos)
    retreat[0] -= 2.0 * u
    clearance = motion(retreat, 1.0, 0, 6)
    if not active():
        return
    receiving = robo.state(1)
    print('Handoff holding', receiving.holding, 'remaining', receiving.steps_left)
    if not receiving.holding:
        print('No confirmed receiver constraint; not transporting an unheld needle')
        return
    if clearance is None or not clearance.reached:
        clearance = motion(retreat, 1.0, 0, 2)
        if not active():
            return
        if clearance is None or not clearance.reached:
            print('Donor clearance incomplete')
            return

    for attempt in range(2):
        if not active():
            return
        receiving = robo.state(1)
        if not receiving.holding:
            print('Receiver lost holding during delivery')
            return
        target = receiving.place_point
        if target is None:
            target = [receiving.tip_pos[i] + receiving.desired_goal[i] - receiving.achieved_goal[i] for i in range(3)]
        delivery = motion(target, -1.0, 1, 12)
        print('Delivery', delivery)
        if not active():
            return
        if delivery is None:
            return
        if not delivery.reached and delivery.steps_used == 0:
            return


run_handoff()
s = robo.state(1)
print('Native outcome', 'success', s.success, 'holding', s.holding,
      'goal distance', s.goal_dist, 'steps', s.step, 'remaining', s.steps_left)
