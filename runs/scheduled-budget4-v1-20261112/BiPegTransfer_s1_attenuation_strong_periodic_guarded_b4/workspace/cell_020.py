if running() and (not robo.state(0).holding):
    print(robo.set_gripper(True, arm=0, steps=1))