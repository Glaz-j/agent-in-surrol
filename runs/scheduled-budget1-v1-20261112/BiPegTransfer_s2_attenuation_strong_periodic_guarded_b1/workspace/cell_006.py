def move(p, grip, arm, steps, speed, **kwargs):
    if not active():
        return None
    r = robo.move_to(list(p), grip, arm=arm, max_steps=min(steps, robo.state().steps_left), step_clip=speed, **kwargs)
    print('move', arm, r)
    return r