if arrived and (not s.terminated) and (not s.truncated):
    print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))