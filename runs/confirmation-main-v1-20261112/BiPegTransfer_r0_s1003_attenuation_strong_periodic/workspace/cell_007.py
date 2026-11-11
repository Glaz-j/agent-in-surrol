if active() and (not robo.state(1).holding):
    print('Close source', robo.set_gripper(True, arm=1, steps=min(2, robo.state().steps_left)))