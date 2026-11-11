if not (s.terminated or s.truncated):
    print('Close:', robo.set_gripper(True, steps=min(4, s.steps_left)))