if active() and robo.state(0).holding:
    a = robo.state(0)
    dest = np.array(a.place_point)
    correction = np.array(a.tip_pos) - np.array(a.grasp_point)
    target = [dest[0] + correction[0], dest[1] + correction[1], a.tip_pos[2]]
    print('Delivery', robo.move_to(target, -1, arm=0, step_clip=0.7 * u, tol=0.002, max_steps=min(8, max(1, a.steps_left - 4))))