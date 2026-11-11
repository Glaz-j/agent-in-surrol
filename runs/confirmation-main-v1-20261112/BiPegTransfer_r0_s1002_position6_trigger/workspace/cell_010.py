if active and (not robo.done):
    print(robo.set_gripper(True, arm=0, steps=3))
    if not robo.state(0).truncated and (not robo.done):
        print(robo.set_gripper(False, arm=1, steps=2))
    print(robo.state(0))
    active = not robo.state(0).truncated