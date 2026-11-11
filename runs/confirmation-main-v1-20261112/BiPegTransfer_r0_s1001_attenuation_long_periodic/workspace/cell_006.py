def transfer_remaining():
    a = robo.state(0)
    b = robo.state(1)
    print('Checkpoint', a, b)
    u = 0.01 * a.world_scale
    ceiling = a.tip_pos[2]
    g = np.array(b.grasp_point)
    high = min(g[2] + 3.0 * u, ceiling)

    def active():
        t = robo.state(0)
        return not t.success and (not t.truncated) and (t.steps_left > 0)

    def move(p, jaw, arm, speed, cap):
        if active():
            result = robo.move_to(list(p), jaw, arm=arm, step_clip=speed, max_steps=min(cap, robo.state().steps_left))
            print('Move', arm, result)
            return result
        return None

    def grip(closed, arm, steps):
        if active():
            print('Grip', arm, robo.set_gripper(closed, arm=arm, steps=min(steps, robo.state().steps_left)))
    move(g, 1, 1, 0.3 * u, 2)
    if not active():
        return
    if np.linalg.norm(np.array(robo.state(1).tip_pos) - g) > 0.12 * u:
        print('Grasp approach remained too far from the object')
        return
    grip(True, 1, 3)
    move([g[0], g[1], high], -1, 1, 0.7 * u, 6)
    if not active():
        return
    print('After lift', robo.state(1))
    if not robo.state(1).holding:
        print('Lift did not establish a grasp; stopping without claiming success')
        return
    a = robo.state(0)
    b = robo.state(1)
    carry = np.array(b.tip_pos)
    carry[1] += 0.3 * u - a.grasp_point[1]
    carry[1] = min(carry[1], -0.05 * u)
    move(carry, -1, 1, 0.7 * u, 4)
    if not active():
        return
    if not robo.state(1).holding:
        print('Source grip lost during carry')
        return
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    hover = handoff.copy()
    hover[2] = ceiling
    yaw = a.object_yaw
    yaw += round((a.tip_euler[2] - yaw) / math.pi) * math.pi
    print('Receiver hover', robo.move_to(list(hover), 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=min(4, robo.state().steps_left)))
    if not active():
        return
    handoff = np.array(robo.state(0).grasp_point)
    move(handoff, 1, 0, 0.4 * u, 4)
    if not active():
        return
    if np.linalg.norm(np.array(robo.state(0).tip_pos) - np.array(robo.state(0).grasp_point)) > 0.12 * u:
        print('Receiver approach did not converge; retaining source grip')
        return
    grip(True, 0, 3)
    grip(False, 1, 2)
    if not active():
        return
    b = robo.state(1)
    move([b.tip_pos[0], b.tip_pos[1], ceiling], 1, 1, u, 3)
    if not active():
        return
    a = robo.state(0)
    print('After handoff', a)
    if not a.holding:
        print('Receiver has no confirmed grasp')
        return
    target = np.array(a.place_point)
    offset = np.array(a.tip_pos) - np.array(a.grasp_point)
    target[:2] += offset[:2]
    target[2] = a.tip_pos[2]
    move(target, -1, 0, 0.7 * u, 6)
    if not active():
        return
    a = robo.state(0)
    if np.linalg.norm(np.array(a.tip_pos)[:2] - target[:2]) > 0.1 * u:
        print('Placement traverse incomplete; retaining grip')
        return
    grip(False, 0, 6)
    if active():
        grip(False, 0, min(4, robo.state().steps_left))