if approach_ok and (not s.terminated) and (not s.truncated):
    print('Close:', robo.set_gripper(True, steps=min(4, s.steps_left)))