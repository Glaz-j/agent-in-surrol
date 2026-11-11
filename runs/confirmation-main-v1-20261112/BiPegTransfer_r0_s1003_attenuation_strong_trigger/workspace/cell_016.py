if running() and robo.state(1).holding:
    a = robo.state(0)
    hover0 = np.array(a.grasp_point)
    hover0[2] = min(ceiling, max(a.tip_pos[2], hover0[2] + 0.7 * u))
    motion(hover0, 1, 0, 1, u, yaw_for(a))
    if running():
        a = robo.state(0)
        motion(a.grasp_point, 1, 0, 2, 0.5 * u)
    if running():
        a = robo.state(0)
        if np.linalg.norm(np.array(a.tip_pos) - np.array(a.grasp_point)) < 0.12 * u:
            jaws(True, 0, 2)
            jaws(False, 1, 1)
            if running():
                a = robo.state(0)
                b = robo.state(1)
                retreat = np.array(b.tip_pos)
                retreat[2] = min(ceiling, retreat[2] + u)
                paired(a.tip_pos, -1, retreat, 1, 1)
    print('Handoff state', robo.state(0), robo.state(1))