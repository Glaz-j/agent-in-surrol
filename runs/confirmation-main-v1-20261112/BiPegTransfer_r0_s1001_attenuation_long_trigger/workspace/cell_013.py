if active() and robo.state(0).holding:
    a = robo.state(0)
    target = np.array(a.tip_pos)
    target[:2] += np.array(a.desired_goal[:2]) - np.array(a.object_pos[:2])
    move(target, -1, 0, 0.7 * u, 6, 0.03 * u)
    if active() and robo.state(0).holding:
        a = robo.state(0)
        error = np.array(a.desired_goal[:2]) - np.array(a.object_pos[:2])
        if np.linalg.norm(error) > 0.08 * u and a.steps_left > 7:
            target = np.array(a.tip_pos)
            target[:2] += error
            move(target, -1, 0, 0.5 * u, 2, 0.03 * u)
        jaw(False, 0, 6)