if active() and robo.state(1).holding:
    a = robo.state(0)
    b = robo.state(1)
    delta_y = -0.5 * (a.grasp_point[1] + b.grasp_point[1])
    destination = np.array(b.tip_pos)
    destination[1] += delta_y
    destination[1] = min(destination[1], 0.0)
    print(robo.move_to(destination.tolist(), -1, arm=1, step_clip=0.7 * u, max_steps=4))