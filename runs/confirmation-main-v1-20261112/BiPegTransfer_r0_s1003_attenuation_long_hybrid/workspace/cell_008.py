if not s1.terminated and (not s1.truncated):
    print(robo.set_gripper(True, arm=1, steps=3))