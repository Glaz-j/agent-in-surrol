if active() and robo.state(0).holding:
    a = robo.state(0)
    destination = np.array(a.place_point)
    destination[2] = a.tip_pos[2]
    print(robo.move_to(destination, -1, arm=0, step_clip=0.7 * u, max_steps=min(7, a.steps_left)))