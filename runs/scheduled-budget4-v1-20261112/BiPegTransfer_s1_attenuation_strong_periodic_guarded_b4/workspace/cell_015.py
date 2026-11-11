def move(target, grip, arm, speed, count):
    if not active():
        return None
    r = robo.move_to(list(target), gripper=grip, arm=arm, step_clip=speed, max_steps=min(count, robo.state().steps_left))
    print(r)
    return r