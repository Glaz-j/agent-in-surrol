if active():
    print('Close source', robo.set_gripper(True, arm=1, steps=min(3, robo.state().steps_left)))