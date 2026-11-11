def run_remaining_transfer():
    a = robo.state(0)
    b = robo.state(1)
    print('Checkpoint', a, b)
    unit = 0.01 * a.world_scale
    ceiling = 0.745 * a.world_scale

    def active():
        st = robo.state(0)
        return not st.terminated and (not st.truncated) and (st.steps_left > 0)

    def move(point, grip, arm, speed, count, yaw=None):
        if not active():
            return None
        budget = min(count, robo.state().steps_left)
        result = robo.move_to(list(point), grip, arm=arm, step_clip=speed, max_steps=budget, target_yaw=yaw)
        print('Move', arm, result)
        return result

    def jaw(closed, arm, count):
        if active():
            print('Jaw', arm, robo.set_gripper(closed, arm=arm, steps=min(count, robo.state().steps_left)))
    initial_grasp = np.array(b.grasp_point)
    carry_z = min(initial_grasp[2] + 3.0 * unit, ceiling - 0.2 * unit)
    approach = move(initial_grasp, 1, 1, 0.3 * unit, 3)
    if not active():
        return
    if approach is not None and (not approach.reached):
        approach = move(np.array(robo.state(1).grasp_point), -1, 1, 0.3 * unit, 4)
    if not active():
        return
    if approach is not None and (not approach.reached):
        print('Grasp approach remains blocked; not assuming contact.', robo.state(1))
        return
    jaw(True, 1, 3)
    b = robo.state(1)
    move([b.tip_pos[0], b.tip_pos[1], carry_z], -1, 1, 0.7 * unit, 6)
    if not active():
        return
    b = robo.state(1)
    print('Lift verification', b)
    if not b.holding:
        print('No verified grasp after lifting; stopping rather than attempting an empty handoff.')
        return
    a = robo.state(0)
    link_delta_y = a.grasp_point[1] - b.tip_pos[1]
    receiving_y = 0.3 * unit
    donor_y = min(-0.1 * unit, receiving_y - link_delta_y)
    move([b.tip_pos[0], donor_y, b.tip_pos[2]], -1, 1, 0.7 * unit, 4)
    if not active():
        return
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    yaw = a.object_yaw
    yaw = a.tip_euler[2] + ((yaw - a.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
    hover = [handoff[0], handoff[1], ceiling]
    move(hover, 1, 0, unit, 3, yaw)
    if not active():
        return
    handoff = np.array(robo.state(0).grasp_point)
    approach = move(handoff, 1, 0, 0.4 * unit, 4)
    if not active():
        return
    if approach is not None and (not approach.reached):
        print('Receiver not at grasp point', robo.state(0))
        return
    jaw(True, 0, 3)
    jaw(False, 1, 2)
    if not active():
        return
    b = robo.state(1)
    move([b.tip_pos[0], b.tip_pos[1], ceiling], 1, 1, unit, 3)
    if not active():
        return
    a = robo.state(0)
    print('Handoff verification', a)
    if not a.holding:
        print('Receiving arm has no verified constraint; not transporting.')
        return
    destination = a.place_point
    remaining = a.steps_left
    travel_budget = max(1, remaining - 6)
    move([destination[0], destination[1], a.tip_pos[2]], -1, 0, 0.7 * unit, min(7, travel_budget))
    if active():
        jaw(False, 0, 6)
    print('Final', robo.state(0), robo.state(1))