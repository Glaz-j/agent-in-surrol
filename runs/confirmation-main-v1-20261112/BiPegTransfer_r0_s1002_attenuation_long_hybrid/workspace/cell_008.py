def move_arm(target, grip, arm, speed, limit):
    if active():
        result = robo.move_to(list(target), grip, arm=arm, step_clip=speed, max_steps=min(limit, robo.state(0).steps_left))
        print('Move', arm, result)