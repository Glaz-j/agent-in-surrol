def needle_handoff():
    if not active():
        return
    s0 = robo.state(0)
    s1 = robo.state(1)
    if s0.grasp_point is None or s1.grasp_point is None:
        print('Missing grasp geometry; no motion issued')
        return
    u = 0.01 * s0.world_scale
    p0 = list(s0.grasp_point)
    p1 = list(s1.grasp_point)
    p1[2] += 0.16 * u
    approach = robo.move_to_both(
        p0, -1.0, p1, 1.0,
        target_angle0=handoff_pitch, target_angle1=handoff_pitch,
        step_clip=0.5 * u, max_steps=min(15, s0.steps_left))
    print('Concurrent handoff approach', approach)
    if not active():
        return
    if not approach.first.reached:
        correction = travel('Donor positioning correction', p0, -1.0, 0, 3)
        if not active():
            return
        if correction is None or not correction.reached:
            print('Donor target not reached; preserving donor grip')
            return
    receiver = robo.state(1)
    if receiver.grasp_point is None:
        return
    g1 = list(receiver.grasp_point)
    hover = list(g1)
    hover[2] += 0.16 * u
    arrival = travel('Live receiver hover', hover, 1.0, 1, 3, handoff_pitch)
    if not active():
        return
    if arrival is None or not arrival.reached:
        arrival = travel('Receiver hover position correction', hover, 1.0, 1, 3)
        if not active():
            return
        if arrival is None or not arrival.reached:
            print('Receiver hover unreachable; preserving donor grip')
            return
    descent = travel('Vertical receiver descent', g1, 1.0, 1, 3, handoff_pitch)
    if not active():
        return
    if descent is None or not descent.reached:
        descent = travel('Receiver descent position correction', g1, 1.0, 1, 3)
        if not active():
            return
        if descent is None or not descent.reached:
            print('Receiver did not reach grasp point; donor remains closed')
            return
    if robo.state(1).steps_left < 15:
        print('Insufficient remaining handoff budget; preserving donor grip')
        return
    jaw('Close receiver before releasing donor', True, 1, 4)
    if not active():
        return
    jaw('Open donor', False, 0, 2)
    if not active():
        return
    retreat = list(robo.state(0).tip_pos)
    retreat[0] -= 2.0 * u
    departure = travel('Donor retreat along negative x only', retreat, 1.0, 0, 6)
    if not active():
        return
    if departure is None or not departure.reached:
        departure = travel('Complete donor clearance', retreat, 1.0, 0, 2)
        if not active():
            return
        if departure is None or not departure.reached:
            print('Donor clearance incomplete; stopping before transport')
            return
    receiver = robo.state(1)
    print('Post-handoff receiver holding', receiver.holding)
    if not receiver.holding:
        print('Transfer not confirmed; no unsupported transport attempted')
        return
    destination = receiver.place_point
    if destination is None:
        destination = receiver.desired_goal
    travel('Receiver delivery', destination, -1.0, 1, 12)
    for correction_index in range(2):
        if not active():
            return
        receiver = robo.state(1)
        if not receiver.holding:
            print('Receiver lost holding; stopping delivery')
            return
        corrected = [receiver.tip_pos[i] + receiver.desired_goal[i] - receiver.achieved_goal[i] for i in range(3)]
        result = travel('Live tracked-point correction', corrected, -1.0, 1, 5)
        if result is None:
            return
        if not result.reached and result.steps_used == 0:
            return

needle_handoff()
final_state = robo.state(1)
print('Native result', 'success', final_state.success, 'truncated', final_state.truncated,
      'steps', final_state.step, 'remaining', final_state.steps_left,
      'goal distance', final_state.goal_dist, 'receiver holding', final_state.holding)
