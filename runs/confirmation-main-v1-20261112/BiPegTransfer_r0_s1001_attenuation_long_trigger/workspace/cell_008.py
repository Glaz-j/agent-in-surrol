def jaw(closed, arm, count):
    if active():
        print(robo.set_gripper(closed, arm=arm, steps=min(count, robo.state(0).steps_left)))