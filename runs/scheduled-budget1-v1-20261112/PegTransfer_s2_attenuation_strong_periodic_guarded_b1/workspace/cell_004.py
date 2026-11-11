if not (s_now.terminated or s_now.truncated):
    print('Close:', robo.set_gripper(True, steps=min(4, s_now.steps_left)))