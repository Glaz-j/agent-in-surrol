if not s.terminated and (not s.truncated) and (not s.holding):
    print('Complete closure:', robo.set_gripper(True, steps=min(2, s.steps_left)))