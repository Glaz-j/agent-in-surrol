def paired(p0, j0, p1, j1, count, angle0=None):
    if running():
        print(robo.move_to_both(list(p0), j0, list(p1), j1, target_angle0=angle0, step_clip=u, max_steps=min(count, robo.state(0).steps_left)))