if active() and receiver_closed:
    print(robo.set_gripper(False, arm=1, steps=min(2, robo.state().steps_left)))