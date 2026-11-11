def move(point, grip, arm, speed, budget):
    if active():
        result = robo.move_to(list(point), grip, arm=arm, step_clip=speed, max_steps=min(budget, robo.state().steps_left))
        print(result)
        return result