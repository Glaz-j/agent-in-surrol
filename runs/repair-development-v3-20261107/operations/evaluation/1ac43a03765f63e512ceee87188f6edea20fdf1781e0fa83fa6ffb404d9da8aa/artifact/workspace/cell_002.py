def needle_handoff():
    if not running():
        return
    s0 = robo.state(0)
    s1 = robo.state(1)
    if s0.n_arms != 2 or s0.grasp_point is None or s1.grasp_point is None:
        print('Required bimanual grasp geometry unavailable')
        return
    u = 0.01 * s0.world_scale
    pitch = -math.pi / 6
    donor_target = list(s0.grasp_point)
    receiver_hover = list(s1.grasp_point)
    receiver_hover[2] += 0.16 * u
    print('Concurrent handoff positioning', donor_target, receiver_hover)
    pair = robo.move_to_both(donor_target, -1.0, receiver_hover, 1.0,
                             target_angle0=pitch, target_angle1=pitch,
                             step_clip=0.5 * u,
                             max_steps=min(15, s0.steps_left))
    print('Concurrent arrival', pair.first.reached, pair.second.reached,
          pair.first.angle_reached, pair.second.angle_reached)
    if not running():
        return
    if not pair.first.reached or not pair.second.reached:
        if robo.state(0).steps_left < 25:
            print('Insufficient reserve for incomplete positioning')
            return
        pair = robo.move_to_both(donor_target, -1.0, receiver_hover, 1.0,
                                 step_clip=0.5 * u,
                                 max_steps=min(4, robo.state(0).steps_left))
        if not running() or not pair.first.reached or not pair.second.reached:
            return

    # This public point already includes the task's grasp correction.
    receiver_grasp = robo.state(1).grasp_point
    if receiver_grasp is None:
        return
    receiver_grasp = list(receiver_grasp)
    receiver_hover = list(receiver_grasp)
    receiver_hover[2] += 0.16 * u
    print('Live receiver alignment', receiver_grasp)
    approach = travel(receiver_hover, 1.0, 1, 3, pitch)
    if not running() or approach is None:
        return
    if not approach.reached:
        approach = travel(receiver_hover, 1.0, 1, 3)
        if not running() or approach is None or not approach.reached:
            return
    descent = travel(receiver_grasp, 1.0, 1, 3, pitch)
    if not running() or descent is None:
        return
    if not descent.reached:
        descent = travel(receiver_grasp, 1.0, 1, 3)
        if not running() or descent is None or not descent.reached:
            return

    # The new jaws must close before the donor is opened.
    jaws(True, 1, 4)
    if not running():
        return
    jaws(False, 0, 2)
    if not running():
        return
    retreat = list(robo.state(0).tip_pos)
    retreat[0] -= 2.0 * u
    print('Donor retreat along negative x')
    withdrawal = travel(retreat, 1.0, 0, 6)
    if not running():
        return
    if withdrawal is None or not withdrawal.reached:
        print('Donor withdrawal incomplete')
        return
    receiver = robo.state(1)
    print('Handoff holding', receiver.holding)
    if not receiver.holding:
        print('Handoff not verified; no blind delivery')
        return

    target = receiver.place_point
    if target is None:
        target = [receiver.tip_pos[i] + receiver.desired_goal[i]
                  - receiver.achieved_goal[i] for i in range(3)]
    print('Closed-jaw delivery', target)
    delivery = travel(target, -1.0, 1, 12)
    if not running():
        return
    receiver = robo.state(1)
    if receiver.holding and receiver.steps_left > 0:
        # Recompute the adapter target instead of assuming the first move won.
        target = receiver.place_point
        if target is None:
            target = [receiver.tip_pos[i] + receiver.desired_goal[i]
                      - receiver.achieved_goal[i] for i in range(3)]
        travel(target, -1.0, 1, min(8, receiver.steps_left))


needle_handoff()
result_state = robo.state(1)
print('Native result', result_state.success, 'holding', result_state.holding,
      'goal distance', result_state.goal_dist, 'steps left', result_state.steps_left)
