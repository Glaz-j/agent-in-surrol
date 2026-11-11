def move_one(point, grip, arm, speed, cap, yaw=None):
    if active():
        print(robo.move_to(list(point), grip, arm=arm, step_clip=speed, max_steps=min(cap, robo.state().steps_left), target_yaw=yaw))