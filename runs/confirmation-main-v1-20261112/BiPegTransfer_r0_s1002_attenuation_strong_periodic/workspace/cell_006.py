def complete_transfer():
    a = robo.state(0)
    b = robo.state(1)
    print('Live checkpoint', a, b)
    u = 0.01 * b.world_scale
    ceiling = max(a.tip_pos[2], b.tip_pos[2])
    g = np.array(b.grasp_point)
    high = min(g[2] + 3.0 * u, ceiling)

    def active():
        s = robo.state(0)
        return not s.success and (not s.truncated) and (s.steps_left > 0)
    if not active():
        return
    result = robo.move_to(g.tolist(), 1, arm=1, step_clip=0.3 * u, max_steps=min(4, robo.state().steps_left))
    print('Repair descent', result)
    if not active():
        return
    if not result.reached:
        b = robo.state(1)
        g = np.array(b.grasp_point)
        result = robo.move_to(g.tolist(), -1, arm=1, step_clip=0.3 * u, max_steps=min(4, b.steps_left))
        print('Closing final approach', result)
        if not active() or not result.reached:
            print('Approach incomplete; no blind transport', robo.state(1))
            return
    print('Source close', robo.set_gripper(True, arm=1, steps=min(3, robo.state().steps_left)))
    if not active():
        return
    b = robo.state(1)
    print('Lift', robo.move_to([b.tip_pos[0], b.tip_pos[1], high], -1, arm=1, step_clip=0.7 * u, max_steps=min(5, b.steps_left)))
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    print('Lift verification', b)
    if not b.holding:
        print('Source grasp did not attach; stopping rather than transporting empty jaws')
        return
    shift_y = -0.5 * (a.grasp_point[1] + b.grasp_point[1])
    receiver_hover = [a.grasp_point[0], max(0.0, a.grasp_point[1] + shift_y), ceiling]
    carrier_target = [b.tip_pos[0], min(0.0, b.tip_pos[1] + shift_y), high]
    yaw0 = a.object_yaw + round((a.tip_euler[2] - a.object_yaw) / math.pi) * math.pi
    print('Midline carry', robo.move_to_both(receiver_hover, 1, carrier_target, -1, target_angle0=yaw0, step_clip=0.7 * u, max_steps=min(8, b.steps_left)))
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    if not b.holding:
        print('Source lost attachment during carry', b)
        return
    handoff = np.array(a.grasp_point)
    yaw0 = a.object_yaw + round((a.tip_euler[2] - a.object_yaw) / math.pi) * math.pi
    print('Correct receiver hover', robo.move_to([handoff[0], handoff[1], ceiling], 1, arm=0, target_yaw=yaw0, step_clip=u, max_steps=min(3, a.steps_left)))
    if not active():
        return
    handoff = np.array(robo.state(0).grasp_point)
    result = robo.move_to(handoff.tolist(), 1, arm=0, step_clip=0.4 * u, max_steps=min(4, robo.state().steps_left))
    print('Receiver descent', result)
    if not active() or not result.reached:
        return
    print('Receiver close', robo.set_gripper(True, arm=0, steps=min(3, robo.state().steps_left)))
    if not active():
        return
    print('Donor release', robo.set_gripper(False, arm=1, steps=1))
    if not active():
        return
    b = robo.state(1)
    print('Donor retreat upward', robo.move_to([b.tip_pos[0], b.tip_pos[1], ceiling], 1, arm=1, step_clip=u, max_steps=min(2, b.steps_left)))
    if not active():
        return
    a = robo.state(0)
    print('Handoff verification', a)
    if not a.holding:
        print('Receiver not attached; retaining closed receiver jaws')
        return
    dest = a.place_point
    delivery = [dest[0], dest[1], a.tip_pos[2]]
    budget = max(1, a.steps_left - 4)
    print('Delivery above target peg', robo.move_to(delivery, -1, arm=0, step_clip=0.7 * u, max_steps=min(6, budget)))
    if not active():
        return
    print('Release and settle', robo.set_gripper(False, arm=0, steps=min(6, robo.state().steps_left)))
    if active():
        print('Additional settling', robo.set_gripper(False, arm=0, steps=min(4, robo.state().steps_left)))