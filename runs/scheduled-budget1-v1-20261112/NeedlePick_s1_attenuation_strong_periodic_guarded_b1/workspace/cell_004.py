if active() and (not s.holding):
    print('Close:', robo.set_gripper(True, steps=min(4, robo.state().steps_left)))