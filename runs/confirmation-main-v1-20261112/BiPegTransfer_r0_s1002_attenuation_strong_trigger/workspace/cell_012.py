def recover_and_transfer():
    a = robo.state(0)
    b = robo.state(1)
    print('live checkpoint', a, b)
    if not active_transfer():
        return
    u = 0.01 * a.world_scale
    ceiling = max(a.tip_pos[2], b.tip_pos[2])
    high = min(ceiling - 0.5 * u, max(b.grasp_point[2] + 3 * u, b.desired_goal[2] + 2.8 * u))
    if not b.holding:
        transfer_jaw(True, 1, 2)
        b = robo.state(1)
        lift = np.array(b.tip_pos)
        lift[2] = high
        hover = np.array(a.tip_pos)
        hover[0] = a.grasp_point[0]
        hover[1] = 0.3 * u
        hover[2] = ceiling
        transfer_pair(hover, 1, lift, -1, 0.8 * u, 4, aligned_angle(a))
    if not active_transfer():
        return
    b = robo.state(1)
    print('source lift verification', b)
    if not b.holding:
        if b.steps_left < 23:
            print('Insufficient budget for another full source acquisition')
            return
        g = np.array(b.grasp_point)
        hover = g.copy()
        hover[2] += 0.8 * u
        transfer_move(hover, 1, 1, u, 3, aligned_angle(b))
        if not active_transfer():
            return
        b = robo.state(1)
        g = np.array(b.grasp_point)
        transfer_move(g, 1, 1, 0.4 * u, 3, tolerance=0.0003 * b.world_scale)
        transfer_jaw(True, 1, 3)
        b = robo.state(1)
        lift = np.array(b.tip_pos)
        lift[2] = high
        transfer_move(lift, -1, 1, 0.8 * u, 4)
        if not active_transfer() or not robo.state(1).holding:
            print('Source recovery did not establish a rigid grasp')
            return
    a = robo.state(0)
    b = robo.state(1)
    carry = np.array(b.tip_pos)
    shift = 0.3 * u - a.grasp_point[1]
    carry[1] = min(-0.1 * u, carry[1] + shift)
    carry[2] = high
    receiver = np.array(a.grasp_point)
    receiver[1] += carry[1] - b.tip_pos[1]
    receiver[2] = ceiling
    transfer_pair(receiver, 1, carry, -1, 0.7 * u, 8, aligned_angle(a))
    if not active_transfer():
        return
    a = robo.state(0)
    b = robo.state(1)
    print('handoff approach state', a, b)
    if not b.holding:
        return
    receiver = np.array(a.grasp_point)
    receiver[2] = ceiling
    transfer_move(receiver, 1, 0, u, 2, aligned_angle(a), 0.0004 * a.world_scale)
    if not active_transfer():
        return
    a = robo.state(0)
    target = np.array(a.grasp_point)
    r = transfer_move(target, 1, 0, 0.5 * u, 3, tolerance=0.0003 * a.world_scale)
    if not active_transfer():
        return
    a = robo.state(0)
    if np.linalg.norm(np.array(a.tip_pos) - np.array(a.grasp_point)) > 0.1 * u:
        print('Receiver did not reach the live grasp point')
        return
    transfer_jaw(True, 0, 3)
    transfer_jaw(False, 1, 1)
    if not active_transfer():
        return
    b = robo.state(1)
    retreat = np.array(b.tip_pos)
    retreat[2] = ceiling
    transfer_move(retreat, 1, 1, u, 2, tolerance=0.0004 * b.world_scale)
    if not active_transfer():
        return
    a = robo.state(0)
    print('receiving grasp verification', a)
    if not a.holding:
        transfer_jaw(True, 0, 1)
        a = robo.state(0)
        if not a.holding:
            return
    destination = np.array(a.tip_pos)
    destination[:2] += np.array(a.desired_goal[:2]) - np.array(a.object_pos[:2])
    remaining = a.steps_left
    if remaining <= 3:
        return
    transfer_move(destination, -1, 0, 0.7 * u, remaining - 3, tolerance=0.0004 * a.world_scale)
    if not active_transfer():
        return
    a = robo.state(0)
    error = np.linalg.norm(np.array(a.object_pos[:2]) - np.array(a.desired_goal[:2]))
    if error > 0.15 * u and a.steps_left > 4:
        correction = np.array(a.tip_pos)
        correction[:2] += np.array(a.desired_goal[:2]) - np.array(a.object_pos[:2])
        transfer_move(correction, -1, 0, 0.5 * u, a.steps_left - 3)
    if active_transfer():
        transfer_jaw(False, 0, min(6, robo.state(0).steps_left))
    if active_transfer():
        transfer_jaw(False, 0, min(6, robo.state(0).steps_left))
recover_and_transfer()
print('Authoritative final state', robo.state(0), robo.state(1))