if active() and robo.state(1).holding:
    a = robo.state(0)
    b = robo.state(1)
    separation = a.grasp_point[1] - b.grasp_point[1]
    target = np.array(b.tip_pos)
    target[1] += -0.5 * separation - b.grasp_point[1]
    print(robo.move_to(target, -1, arm=1, step_clip=0.7 * u, max_steps=min(5, b.steps_left)))