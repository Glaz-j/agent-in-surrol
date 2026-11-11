if approach_ok and (not s.holding) and (not s.terminated) and (not s.truncated):
    print('Close:', robo.set_gripper(True, steps=min(3, s.steps_left)))