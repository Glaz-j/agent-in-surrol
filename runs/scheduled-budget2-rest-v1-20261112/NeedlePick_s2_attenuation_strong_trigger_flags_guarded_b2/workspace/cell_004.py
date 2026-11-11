if not live.terminated and (not live.truncated):
    print('Close:', robo.set_gripper(True, steps=min(4, live.steps_left)))