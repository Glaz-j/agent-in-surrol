def complete_transfer():
    a = robo.state(0)
    b = robo.state(1)
    print('Checkpoint', a, b)
    u = 0.01 * a.world_scale
    ceiling = max(a.tip_pos[2], b.tip_pos[2])

    def active():
        s = robo.state(0)
        return not s.terminated and (not s.truncated)

    def move(point, grip, arm, speed, limit):
        if not active():
            return None
        result = robo.move_to(list(point), grip, arm=arm, step_clip=speed, max_steps=min(limit, robo.state().steps_left))
        print('Move', arm, result)
        return result

    def jaw(closed, arm, count):
        if active():
            print('Jaw', arm, robo.set_gripper(closed, arm=arm, steps=min(count, robo.state().steps_left)))
    if not active():
        return
    g = np.array(b.grasp_point)
    high = min(g[2] + 3.0 * u, ceiling)
    result = move(g, -1, 1, 0.3 * u, 4)
    if not active():
        return
    if result is None or not result.reached:
        print('Grasp approach remains blocked', robo.state(1))
        return
    jaw(True, 1, 2)
    move([g[0], g[1], high], -1, 1, 0.7 * u, 5)
    if not active():
        return
    b = robo.state(1)
    print('Lift verification', b)
    if not b.holding:
        print('No verified source grasp; stopping rather than transporting an empty tool')
        return
    a = robo.state(0)
    offset = np.array(a.grasp_point) - np.array(b.tip_pos)
    carry = np.array(b.tip_pos)
    carry[1] = 0.3 * u - offset[1]
    carry[2] = high
    move(carry, -1, 1, 0.7 * u, 5)
    if not active() or not robo.state(1).holding:
        return
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    hover = handoff.copy()
    hover[2] = ceiling
    angle = a.object_yaw
    angle += round((a.tip_euler[2] - angle) / math.pi) * math.pi
    print('Handoff hover', robo.move_to(list(hover), 1, arm=0, target_yaw=angle, step_clip=u, max_steps=min(3, robo.state().steps_left)))
    if not active():
        return
    handoff = np.array(robo.state(0).grasp_point)
    result = move(handoff, 1, 0, 0.4 * u, 4)
    if not active():
        return
    if result is None or not result.reached:
        print('Receiver approach not reached; retaining source grasp')
        return
    jaw(True, 0, 3)
    jaw(False, 1, 1)
    if not active():
        return
    b = robo.state(1)
    move([b.tip_pos[0], b.tip_pos[1], ceiling], 1, 1, u, 2)
    if not active():
        return
    a = robo.state(0)
    print('Handoff verification', a)
    if not a.holding:
        print('Receiver did not acquire the block')
        return
    destination = np.array(a.place_point)
    destination[:2] = np.array(a.desired_goal)[:2] + np.array(a.tip_pos)[:2] - np.array(a.object_pos)[:2]
    destination[2] = a.tip_pos[2]
    remaining = a.steps_left
    if remaining > 5:
        move(destination, -1, 0, 0.7 * u, remaining - 5)
    if active():
        jaw(False, 0, min(6, robo.state().steps_left))
    if active() and robo.state().steps_left > 0:
        jaw(False, 0, min(4, robo.state().steps_left))