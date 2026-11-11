def move(point, grip, arm, speed, cap, tolerance):
    if active():
        result = robo.move_to(list(point), grip, arm=arm, step_clip=speed, tol=tolerance, max_steps=min(cap, robo.state(0).steps_left))
        print(result)
        return result
    return None