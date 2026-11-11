if active() and ready:
    print('close receiver', robo.set_gripper(True, arm=0, steps=budget(3)))