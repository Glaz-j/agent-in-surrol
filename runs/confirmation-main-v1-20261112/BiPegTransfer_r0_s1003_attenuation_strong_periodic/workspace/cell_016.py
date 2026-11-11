if active() and handoff_ready:
    print('Release donor', robo.set_gripper(False, arm=1, steps=1))