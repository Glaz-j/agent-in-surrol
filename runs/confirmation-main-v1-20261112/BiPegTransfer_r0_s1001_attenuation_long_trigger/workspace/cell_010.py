if active() and robo.state(1).holding:
    a = robo.state(0)
    b = robo.state(1)
    span_y = a.grasp_point[1] - b.grasp_point[1]
    target = np.array(b.tip_pos)
    target[1] += -0.5 * span_y - b.grasp_point[1]
    move(target, -1, 1, 0.7 * u, 4, 0.04 * u)
print('Handoff geometry:', robo.state(0))