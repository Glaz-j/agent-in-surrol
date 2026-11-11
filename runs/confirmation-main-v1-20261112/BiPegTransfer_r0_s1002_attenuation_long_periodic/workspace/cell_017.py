if active() and ready:
    print('drop and settle', robo.set_gripper(False, arm=0, steps=budget(6)))