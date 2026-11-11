if active() and robo.state(0).holding:
    a = robo.state(0)
    error_xy = np.linalg.norm(np.array(a.achieved_goal[:2]) - np.array(a.desired_goal[:2]))
    if error_xy < 0.4 * u:
        print('Release and settle', robo.set_gripper(False, arm=0, steps=min(6, a.steps_left)))