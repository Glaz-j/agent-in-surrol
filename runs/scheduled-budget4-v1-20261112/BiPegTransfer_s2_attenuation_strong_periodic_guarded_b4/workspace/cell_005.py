def complete_transfer():
    a = robo.state(0)
    b = robo.state(1)
    print('Checkpoint states:', a, b)
    if a.success or a.truncated:
        return
    u = 0.01 * a.world_scale
    ceiling = 0.745 * a.world_scale
    source = np.array(b.grasp_point, dtype=float)
    carry_z = min(source[2] + 3.0 * u, ceiling)

    def live():
        s = robo.state(0)
        return not (s.success or s.truncated)

    def move(point, jaw, arm, speed, limit, **kwargs):
        if not live():
            return None
        result = robo.move_to(list(point), jaw, arm=arm, step_clip=speed, max_steps=min(limit, robo.state().steps_left), **kwargs)
        print('Move arm', arm, result)
        return result

    def grip(close, arm, steps):
        if live():
            print('Jaw arm', arm, robo.set_gripper(close, arm=arm, steps=min(steps, robo.state().steps_left)))
    if not b.holding:
        approach = move(source, -1, 1, 0.4 * u, 4)
        if not live():
            return
        if approach is None or not approach.reached:
            print('Final grasp approach remains blocked:', robo.state(1))
            return
        grip(True, 1, 2)
        move([source[0], source[1], carry_z], -1, 1, 0.7 * u, 6)
        b = robo.state(1)
        print('Source lift verification:', b)
        if not live() or not b.holding:
            return
    a = robo.state(0)
    b = robo.state(1)
    link_delta = np.array(a.grasp_point) - np.array(b.tip_pos)
    carry = np.array(b.tip_pos)
    carry[1] = min(-0.005, max(-0.045, 0.018 - link_delta[1]))
    carry[2] = carry_z
    move(carry, -1, 1, 0.7 * u, 8)
    if not live() or not robo.state(1).holding:
        print('Source hold lost during carry:', robo.state(1))
        return
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    if handoff[1] < -0.018:
        print('Receiving grasp is outside the receiving workspace:', a)
        return
    yaw = a.object_yaw
    yaw += round((a.tip_euler[2] - yaw) / math.pi) * math.pi
    hover = handoff.copy()
    hover[2] = ceiling
    move(hover, 1, 0, u, 4, target_yaw=yaw)
    if not live():
        return
    handoff = np.array(robo.state(0).grasp_point)
    reached = move(handoff, 1, 0, 0.4 * u, 4)
    if not live() or reached is None or (not reached.reached):
        print('Receiving approach incomplete:', robo.state(0))
        return
    grip(True, 0, 3)
    grip(False, 1, 2)
    if not live():
        return
    b = robo.state(1)
    move([b.tip_pos[0], b.tip_pos[1], ceiling], 1, 1, u, 2)
    a = robo.state(0)
    print('Handoff verification:', a)
    if not live() or not a.holding:
        return
    destination = np.array(a.place_point)
    destination[2] = a.tip_pos[2]
    delivery = move(destination, -1, 0, 0.7 * u, 7)
    if not live():
        return
    if delivery is None or not delivery.reached:
        print('Delivery incomplete:', robo.state(0))
        return
    grip(False, 0, 6)
    print('Native result:', robo.state(0))