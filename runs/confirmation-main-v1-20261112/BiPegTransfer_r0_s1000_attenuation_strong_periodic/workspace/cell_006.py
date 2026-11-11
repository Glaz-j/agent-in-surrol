def complete_transfer():
    a = robo.state(0)
    b = robo.state(1)
    print('Checkpoint', a, b)
    unit = 0.01 * a.world_scale
    ceiling = a.tip_pos[2]
    original_grasp = np.array(b.grasp_point)
    carry_z = min(ceiling - 0.4 * unit, original_grasp[2] + 3.0 * unit)

    def active():
        s = robo.state(0)
        return not s.terminated and (not s.truncated) and (s.steps_left > 0)

    def move(point, jaw, arm, speed, count):
        if active():
            result = robo.move_to(list(point), jaw, arm=arm, step_clip=speed, max_steps=min(count, robo.state().steps_left))
            print('Move', arm, result)
            return result
        return None

    def grip(closed, arm, count):
        if active():
            print('Grip', arm, robo.set_gripper(closed, arm=arm, steps=min(count, robo.state().steps_left)))
    result = move(original_grasp, 1, 1, 0.3 * unit, 2)
    if not active():
        return
    if result is not None and (not result.reached):
        target = np.array(robo.state(1).grasp_point)
        result = move(target, -1, 1, 0.3 * unit, 3)
    if not active():
        return
    b = robo.state(1)
    if np.linalg.norm(np.array(b.tip_pos) - np.array(b.grasp_point)) > 0.15 * unit:
        print('Grasp approach remained obstructed; no blind transport.', b)
        return
    grip(True, 1, 3)
    b = robo.state(1)
    move([b.tip_pos[0], b.tip_pos[1], carry_z], -1, 1, 0.7 * unit, 6)
    if not active():
        return
    print('Lift verification', robo.state(1))
    if not robo.state(1).holding:
        print('No grasp constraint after lift; transfer not confirmed.')
        return
    a = robo.state(0)
    b = robo.state(1)
    span_y = a.grasp_point[1] - b.grasp_point[1]
    handoff_y = -abs(span_y) / 2.0
    move([b.tip_pos[0], handoff_y, carry_z], -1, 1, 0.7 * unit, 5)
    if not active():
        return
    if not robo.state(1).holding:
        print('Object lost during carry', robo.state(1))
        return
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    angle = a.object_yaw
    angle += round((a.tip_euler[2] - angle) / math.pi) * math.pi
    print('Handoff hover', robo.move_to([handoff[0], handoff[1], ceiling], 1, arm=0, target_yaw=angle, step_clip=unit, max_steps=min(3, a.steps_left)))
    if not active():
        return
    handoff = np.array(robo.state(0).grasp_point)
    approach = move(handoff, 1, 0, 0.4 * unit, 4)
    if not active():
        return
    if approach is not None and (not approach.reached):
        if np.linalg.norm(np.array(robo.state(0).tip_pos) - np.array(robo.state(0).grasp_point)) > 0.15 * unit:
            print('Handoff approach failed; retaining source grip.')
            return
    grip(True, 0, 3)
    grip(False, 1, 1)
    if not active():
        return
    b = robo.state(1)
    move([b.tip_pos[0], b.tip_pos[1], ceiling], 1, 1, unit, 2)
    if not active():
        return
    a = robo.state(0)
    print('Handoff verification', a)
    if not a.holding:
        grip(True, 0, 1)
        if not active() or not robo.state(0).holding:
            print('Receiving arm did not acquire the block', robo.state(0))
            return
    a = robo.state(0)
    destination = np.array(a.place_point)
    move([destination[0], destination[1], a.tip_pos[2]], -1, 0, 0.8 * unit, max(1, min(9, a.steps_left - 5)))
    if not active():
        return
    a = robo.state(0)
    error = np.array(a.desired_goal) - np.array(a.achieved_goal)
    if a.holding and a.steps_left > 6 and (np.linalg.norm(error[:2]) > 0.12 * unit):
        corrected = np.array(a.tip_pos)
        corrected[:2] += error[:2]
        move(corrected, -1, 0, 0.5 * unit, min(2, a.steps_left - 5))
    grip(False, 0, 6)
    if active():
        grip(False, 0, min(3, robo.state().steps_left))