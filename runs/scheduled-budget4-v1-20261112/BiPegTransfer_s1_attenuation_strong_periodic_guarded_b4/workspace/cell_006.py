def move_checked(target, grip, arm, clip, limit, **kwargs):
    if not live():
        return None
    result = robo.move_to(list(target), grip, arm=arm, step_clip=clip, max_steps=min(limit, robo.state().steps_left), **kwargs)
    print(result)
    return result