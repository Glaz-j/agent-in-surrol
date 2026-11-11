if active() and receiver_ready:
    print(robo.set_gripper(False, arm=1, steps=min(2, robo.state(1).steps_left)))