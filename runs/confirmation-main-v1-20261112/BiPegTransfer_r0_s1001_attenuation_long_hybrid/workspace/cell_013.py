if active() and robo.state(1).holding:
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    hover = handoff.copy()
    hover[2] = min(ceiling, handoff[2] + 0.8 * u)
    yaw = a.tip_euler[2] + ((a.object_yaw - a.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
    print(robo.move_to(hover.tolist(), 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=3))
    if active():
        handoff = np.array(robo.state(0).grasp_point)
        print(robo.move_to(handoff.tolist(), 1, arm=0, step_clip=0.4 * u, max_steps=5))
    if active():
        a = robo.state(0)
        grasp_error = np.linalg.norm(np.array(a.tip_pos) - np.array(a.grasp_point))
        if grasp_error < 0.06 * u:
            print(robo.set_gripper(True, arm=0, steps=3))
            if active():
                print(robo.set_gripper(False, arm=1, steps=2))