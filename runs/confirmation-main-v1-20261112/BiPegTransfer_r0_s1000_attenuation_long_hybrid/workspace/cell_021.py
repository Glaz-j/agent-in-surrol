if active() and delivery_ready:
    print(robo.set_gripper(False, arm=0, steps=min(6, robo.state().steps_left)))