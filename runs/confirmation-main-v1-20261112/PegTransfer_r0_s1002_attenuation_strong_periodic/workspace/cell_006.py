if not s.terminated and (not s.truncated):
    print(robo.set_gripper(True, steps=min(3, s.steps_left)))