if active() and robo.state(0).holding:
    print(robo.set_gripper(False, arm=0, steps=min(6, robo.state(0).steps_left)))