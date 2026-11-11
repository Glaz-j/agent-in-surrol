if active() and ready:
    print('release donor', robo.set_gripper(False, arm=1, steps=1))