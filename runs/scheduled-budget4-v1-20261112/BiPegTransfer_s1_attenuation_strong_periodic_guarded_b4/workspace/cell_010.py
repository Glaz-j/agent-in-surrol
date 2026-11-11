def move_checked(target, grip, arm, clip, limit, **kwargs):
    if not live():
        return None
    r = robo.move_to(list(target), grip, arm=arm, step_clip=clip, max_steps=min(limit, robo.state().steps_left), **kwargs)
    print(r)
    return r