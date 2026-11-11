if active() and receiver_ready:
    print(robo.set_gripper(True, arm=0, steps=min(3, robo.state(0).steps_left)))