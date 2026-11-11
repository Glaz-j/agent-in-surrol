def complete_transfer():
    s0, s1 = (robo.state(0), robo.state(1))
    print('Checkpoint', s0, s1)
    u = 0.01 * s0.world_scale

    def active():
        s = robo.state()
        return not (s.success or s.truncated)

    def move(xyz, grip, arm, speed, steps, **kw):
        if not active():
            return None
        remaining = robo.state().steps_left
        result = robo.move_to(list(xyz), grip, arm=arm, step_clip=speed, max_steps=min(steps, remaining), **kw)
        print('Move', arm, result)
        return result

    def jaw(close, arm, steps):
        if active():
            print('Jaw', arm, robo.set_gripper(close, arm=arm, steps=min(steps, robo.state().steps_left)))
    if not active():
        return
    g = np.array(s1.grasp_point)
    high = min(g[2] + 3 * u, 3.725)
    result = move(g, 1, 1, 0.3 * u, 4)
    if not active():
        return
    residual = np.linalg.norm(np.array(robo.state(1).tip_pos) - g)
    if residual > 0.002:
        result = move(robo.state(1).grasp_point, -1, 1, 0.3 * u, 3)
    if not active():
        return
    s1 = robo.state(1)
    if np.linalg.norm(np.array(s1.tip_pos) - np.array(s1.grasp_point)) > 0.008:
        print('Approach remains blocked; not attempting an empty lift.', s1)
        return
    jaw(True, 1, 3)
    s1 = robo.state(1)
    move([s1.tip_pos[0], s1.tip_pos[1], high], -1, 1, 0.7 * u, 6)
    if not active():
        return
    s1 = robo.state(1)
    print('Lift verification', s1)
    if not s1.holding:
        print('No verified grasp after lift; stop for replanning.')
        return
    s0 = robo.state(0)
    target1 = np.array(s1.tip_pos)
    target1[1] += 0.018 - s0.grasp_point[1]
    target1[1] = min(target1[1], -0.002)
    move(target1, -1, 1, 0.7 * u, 3)
    if not active():
        return
    s0, s1 = (robo.state(0), robo.state(1))
    if not s1.holding:
        print('Source grip lost before handoff', s1)
        return
    handoff = np.array(s0.grasp_point)
    move([handoff[0], handoff[1], 3.725], 1, 0, u, 3, target_yaw=s0.object_yaw + math.pi)
    handoff = np.array(robo.state(0).grasp_point)
    result = move(handoff, 1, 0, 0.4 * u, 4)
    if not active():
        return
    if np.linalg.norm(np.array(robo.state(0).tip_pos) - np.array(robo.state(0).grasp_point)) > 0.006:
        print('Receiving arm did not reach grasp point; retaining source grip.')
        return
    jaw(True, 0, 3)
    jaw(False, 1, 1)
    s1 = robo.state(1)
    move([s1.tip_pos[0], s1.tip_pos[1], 3.725], 1, 1, u, 2)
    if not active():
        return
    s0 = robo.state(0)
    print('Handoff verification', s0)
    if not s0.holding:
        print('Receiving arm has not secured object; stop for replanning.')
        return
    dest = s0.place_point
    travel_steps = max(1, robo.state().steps_left - 6)
    result = move([dest[0], dest[1], s0.tip_pos[2]], -1, 0, 0.7 * u, travel_steps)
    if not active():
        return
    if np.linalg.norm(np.array(robo.state(0).tip_pos[:2]) - np.array(dest[:2])) > 0.008:
        print('Delivery target not reached; retaining grip.', robo.state(0))
        return
    jaw(False, 0, 6)