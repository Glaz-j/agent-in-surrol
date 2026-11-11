if active() and (not robo.state(1).holding):
    print(robo.set_gripper(True, arm=1, steps=3))