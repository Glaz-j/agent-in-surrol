def transfer_remaining():
    a = robo.state(0)
    b = robo.state(1)
    print('Checkpoint', a, b)
    u = 0.01 * b.world_scale
    ceiling = max(a.tip_pos[2], b.tip_pos[2])
    high = min(ceiling, b.grasp_point[2] + 3.0 * u)

    def active():
        s = robo.state(0)
        return not s.terminated and (not s.truncated) and (s.steps_left > 0)

    def nearest_yaw(s):
        return s.object_yaw + round((s.tip_euler[2] - s.object_yaw) / math.pi) * math.pi
    if not active():
        return
    print('Lift existing closed grasp', robo.move_to_both(list(a.tip_pos), 1, [b.tip_pos[0], b.tip_pos[1], high], -1, target_angle0=nearest_yaw(a), step_clip=0.7 * u, tol=0.05 * u, max_steps=min(5, b.steps_left)))
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    print('Lift verification', b)
    if not b.holding:
        print('Lift did not establish a grasp; transfer cannot proceed safely.')
        return
    shift = -0.5 * (a.grasp_point[1] + b.grasp_point[1])
    donor = [b.tip_pos[0], min(0.0, b.tip_pos[1] + shift), b.tip_pos[2]]
    receiver = [a.grasp_point[0], max(0.0, a.grasp_point[1] + shift), ceiling]
    print('Concurrent midline carry', robo.move_to_both(receiver, 1, donor, -1, target_angle0=nearest_yaw(a), step_clip=0.7 * u, tol=0.05 * u, max_steps=min(8, b.steps_left)))
    if not active():
        return
    a = robo.state(0)
    b = robo.state(1)
    if not b.holding:
        print('Donor lost grasp during transport', b)
        return
    g = a.grasp_point
    print('Live receiver hover correction', robo.move_to([g[0], g[1], ceiling], 1, arm=0, target_yaw=nearest_yaw(a), step_clip=u, tol=0.04 * u, max_steps=min(2, a.steps_left)))
    if not active():
        return
    a = robo.state(0)
    g = a.grasp_point
    descent = robo.move_to(list(g), 1, arm=0, step_clip=0.4 * u, max_steps=min(4, a.steps_left))
    print('Receiver vertical approach', descent)
    if not active():
        return
    a = robo.state(0)
    if np.linalg.norm(np.array(a.tip_pos) - np.array(a.grasp_point)) > 0.08 * u:
        print('Receiver is not sufficiently close for handoff', a)
        return
    print('Close receiving jaws first', robo.set_gripper(True, arm=0, steps=min(3, a.steps_left)))
    if not active():
        return
    print('Release donor second', robo.set_gripper(False, arm=1, steps=1))
    if not active():
        return
    b = robo.state(1)
    print('Clear donor upward', robo.move_to([b.tip_pos[0], b.tip_pos[1], ceiling], 1, arm=1, step_clip=u, tol=0.05 * u, max_steps=min(2, b.steps_left)))
    if not active():
        return
    a = robo.state(0)
    print('Receiver attachment', a)
    if not a.holding:
        print('No receiver attachment verified; retaining receiving grip.')
        return
    delta = np.array(a.desired_goal) - np.array(a.object_pos)
    target = np.array(a.tip_pos)
    target[:2] = target[:2] + delta[:2]
    travel_budget = min(5, max(1, a.steps_left - 4))
    print('Carry above goal peg', robo.move_to(target.tolist(), -1, arm=0, step_clip=0.7 * u, tol=0.04 * u, max_steps=travel_budget))
    if not active():
        return
    a = robo.state(0)
    print('Pre-release state', a)
    if not a.holding:
        print('Object detached before planned release')
        return
    xy_error = np.linalg.norm(np.array(a.object_pos[:2]) - np.array(a.desired_goal[:2]))
    if xy_error > 0.15 * u and a.steps_left > 5:
        correction = np.array(a.tip_pos)
        correction[:2] += np.array(a.desired_goal[:2]) - np.array(a.object_pos[:2])
        print('Final live horizontal correction', robo.move_to(correction.tolist(), -1, arm=0, step_clip=0.7 * u, tol=0.04 * u, max_steps=min(2, a.steps_left - 4)))
    if not active():
        return
    print('Release above fixture and settle', robo.set_gripper(False, arm=0, steps=min(6, robo.state(0).steps_left)))
    if active():
        print('Continue settling', robo.set_gripper(False, arm=0, steps=min(6, robo.state(0).steps_left)))