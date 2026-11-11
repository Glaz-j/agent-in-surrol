def grip(closed, arm, count):
    if active():
        print(robo.set_gripper(closed, arm=arm, steps=min(count, robo.state(arm).steps_left)))