if not s.terminated and (not s.truncated):
    print(robo.set_gripper(True, steps=min(4, s.steps_left)))