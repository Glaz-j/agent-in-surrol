def move_phase(point, grip, arm, speed, budget, yaw=None):
    if active():
        result = robo.move_to(point, gripper=grip, arm=arm, target_yaw=yaw, step_clip=speed, max_steps=min(budget, robo.state().steps_left))
        print(result)
        return result
    return None