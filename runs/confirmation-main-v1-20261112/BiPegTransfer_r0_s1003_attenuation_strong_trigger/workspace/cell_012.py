def jaws(closed, arm, count):
    if running():
        print(robo.set_gripper(closed, arm=arm, steps=min(count, robo.state(arm).steps_left)))