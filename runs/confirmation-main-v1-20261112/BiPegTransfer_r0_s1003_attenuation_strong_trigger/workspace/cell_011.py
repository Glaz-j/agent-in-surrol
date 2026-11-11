def motion(p, jaw, arm, count, speed, yaw=None):
    if running():
        print(robo.move_to(list(p), jaw, arm=arm, target_yaw=yaw, step_clip=speed, max_steps=min(count, robo.state(arm).steps_left)))