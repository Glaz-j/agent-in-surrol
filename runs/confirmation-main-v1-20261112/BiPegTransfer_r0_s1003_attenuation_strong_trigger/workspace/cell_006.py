def move(point, jaw, arm, speed, budget, yaw=None):
    if active():
        q = robo.state(arm)
        print(robo.move_to(list(point), jaw, arm=arm, step_clip=speed, max_steps=min(budget, q.steps_left), target_yaw=yaw))