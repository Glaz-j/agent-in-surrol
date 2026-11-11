def complete_transfer():
    a = robo.state(0)
    b = robo.state(1)
    print('checkpoint', a, b)
    u = 0.01 * b.world_scale
    ceiling = max(a.tip_pos[2], b.tip_pos[2])
    g = np.array(b.grasp_point, dtype=float)
    high = min(g[2] + 3.0 * u, ceiling)

    def live():
        s = robo.state(0)
        return not s.terminated and (not s.truncated) and (s.steps_left > 0)

    def move(p, grip, arm, speed, limit, yaw=None):
        if not live():
            return None
        n = min(limit, robo.state(0).steps_left)
        r = robo.move_to(list(p), grip, arm=arm, step_clip=speed, max_steps=n, target_yaw=yaw)
        print('move', arm, r)
        return r

    def jaw(closed, arm, count):
        if live():
            print('jaw', arm, robo.set_gripper(closed, arm=arm, steps=min(count, robo.state(0).steps_left)))
    r = move(g, 1, 1, 0.3 * u, 3)
    if not live():
        return
    if not r.reached:
        r = move(g, -1, 1, 0.3 * u, 4)
    if not live():
        return
    if r is None or not r.reached:
        print('Source approach still blocked; no blind transport', robo.state(1))
        return
    jaw(True, 1, 3)
    move([g[0], g[1], high], -1, 1, 0.7 * u, 6)
    if not live():
        return
    b = robo.state(1)
    print('lift verification', b)
    if not b.holding:
        print('Source grasp did not attach; stopping rather than assuming a grasp')
        return
    a = robo.state(0)
    receiving_y = 0.3 * u
    shift_y = receiving_y - a.grasp_point[1]
    carry = np.array(b.tip_pos, dtype=float)
    carry[1] = min(-0.1 * u, carry[1] + shift_y)
    carry[2] = high
    move(carry, -1, 1, 0.7 * u, 8)
    if not live():
        return
    a = robo.state(0)
    b = robo.state(1)
    print('midline', a, b)
    if not b.holding:
        return
    handoff = np.array(a.grasp_point, dtype=float)
    hover = handoff.copy()
    hover[2] = min(ceiling, handoff[2] + 0.8 * u)
    yaw = a.object_yaw
    if abs(math.atan2(math.sin(yaw + math.pi - a.tip_euler[2]), math.cos(yaw + math.pi - a.tip_euler[2]))) < abs(math.atan2(math.sin(yaw - a.tip_euler[2]), math.cos(yaw - a.tip_euler[2]))):
        yaw += math.pi
    move(hover, 1, 0, u, 3, yaw)
    if not live():
        return
    handoff = np.array(robo.state(0).grasp_point, dtype=float)
    r = move(handoff, 1, 0, 0.4 * u, 4)
    if not live():
        return
    if r is None or not r.reached:
        print('Receiving approach not reached', robo.state(0))
        return
    jaw(True, 0, 3)
    jaw(False, 1, 1)
    if not live():
        return
    b = robo.state(1)
    move([b.tip_pos[0], b.tip_pos[1], ceiling], 1, 1, u, 2)
    if not live():
        return
    a = robo.state(0)
    print('handoff verification', a)
    if not a.holding:
        jaw(True, 0, 1)
        a = robo.state(0)
    if not a.holding:
        print('Handoff did not attach')
        return
    destination = np.array(a.place_point, dtype=float)
    destination[2] = a.tip_pos[2]
    available = robo.state(0).steps_left
    if available > 5:
        r = move(destination, -1, 0, 0.7 * u, available - 5)
    if not live():
        return
    a = robo.state(0)
    print('delivery', a)
    if np.linalg.norm(np.array(a.tip_pos[:2]) - destination[:2]) < 0.15 * u:
        jaw(False, 0, min(6, a.steps_left))
    print('final backend state', robo.state(0))