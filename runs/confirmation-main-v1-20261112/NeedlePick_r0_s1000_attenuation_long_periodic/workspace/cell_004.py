if not s.terminated and (not s.truncated):
    print('Close at stalled approach:', robo.set_gripper(True, steps=min(4, s.steps_left)))