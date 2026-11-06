def handoff_policy():
    if not active():
        return
    s0 = robo.state(0)
    s1 = robo.state(1)
    if s0.n_arms != 2 or s0.grasp_point is None or s1.grasp_point is None:
        print('Expected two arms and public needle grasp points; no motion issued.')
        return
    u = 0.01 * s0.world_scale
    pitch = -math.pi / 6
    p0 = list(s0.grasp_point)
    p1 = list(s1.grasp_point)
    p1[2] += 0.16 * u
    print('Handoff travel', p0, p1)
    pair = robo.move_to_both(p0, -1, p1, 1,
                            target_angle0=pitch, target_angle1=pitch,
                            step_clip=0.5 * u,
                            max_steps=min(15, s0.steps_left))
    print('Travel arrival', pair.first.reached, pair.second.reached)
    if not active():
        return
    if not pair.first.reached or not pair.second.reached:
        pair = robo.move_to_both(p0, -1, p1, 1,
                                step_clip=0.5 * u,
                                max_steps=min(4, robo.state(0).steps_left))
        if not active():
            return
        if not pair.first.reached or not pair.second.reached:
            print('Handoff travel incomplete; retaining donor grip.')
            return

    g1 = list(robo.state(1).grasp_point)
    hover = list(g1)
    hover[2] += 0.16 * u
    approach = travel(hover, 1, 1, 3, pitch)
    if not active():
        return
    if not approach.reached:
        approach = travel(hover, 1, 1, 3)
        if not active():
            return
        if not approach.reached:
            print('Receiver hover incomplete; retaining donor grip.')
            return
    descent = travel(g1, 1, 1, 3, pitch)
    if not active():
        return
    if not descent.reached:
        descent = travel(g1, 1, 1, 3)
        if not active():
            return
        if not descent.reached:
            print('Receiver descent incomplete; retaining donor grip.')
            return
    grip = jaws(True, 1, 4)
    print('Receiver closure', grip.jaws_blocked, grip.grasp_constraint)
    if not active():
        return

    # Receiver is closed before the donor opens. Holding may appear only
    # after the donor lets go, so do not reject the grasp prematurely.
    jaws(False, 0, 2)
    if not active():
        return
    retreat = list(robo.state(0).tip_pos)
    retreat[0] -= 2.0 * u
    withdrawal = travel(retreat, 1, 0, 6)
    if not active():
        return
    print('Donor withdrawal', withdrawal.reached,
          'receiver holding', robo.state(1).holding)
    if not withdrawal.reached:
        withdrawal = travel(retreat, 1, 0, 3)
        if not active():
            return
        if not withdrawal.reached:
            print('Donor clearance incomplete; stopping transport.')
            return
    s1 = robo.state(1)
    if not s1.holding:
        print('No confirmed receiver attachment after handoff; no delivery claimed.')
        return

    target = s1.place_point
    if target is None:
        target = s1.desired_goal
    delivery = travel(target, -1, 1, 12)
    print('Delivery', delivery.reached, robo.state(1).success,
          robo.state(1).goal_dist)
    if not active():
        return
    # Refresh the adapter target once if delivery has not yet succeeded.
    s1 = robo.state(1)
    if s1.holding:
        target = s1.place_point
        if target is None:
            target = [s1.tip_pos[i] + s1.desired_goal[i] - s1.achieved_goal[i]
                      for i in range(3)]
        travel(target, -1, 1, 8)


handoff_policy()
last = robo.state(1)
print('Native result', last.success, 'steps', last.step,
      'remaining', last.steps_left, 'goal distance', last.goal_dist)
