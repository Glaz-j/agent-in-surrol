if active():
    print(robo.move_to([g[0], g[1], height], -1, arm=1, step_clip=0.7 * u, max_steps=min(7, robo.state(1).steps_left)))