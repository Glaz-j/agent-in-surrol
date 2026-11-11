if running() and robo.state(1).holding:
    a = robo.state(0)
    b = robo.state(1)
    span = np.array(a.grasp_point) - np.array(b.grasp_point)
    target1 = np.array(b.tip_pos)
    target1[1] += -0.5 * abs(span[1]) - b.grasp_point[1]
    shift = target1 - np.array(b.tip_pos)
    hover0 = np.array(a.grasp_point) + shift
    hover0[2] = min(ceiling, hover0[2] + 0.8 * u)
    paired(hover0, 1, target1, -1, 5, yaw_for(a))
    print('Midline state', robo.state(0), robo.state(1))