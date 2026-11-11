if not s.terminated and (not s.truncated) and transport_ok:
    print(robo.set_gripper(False, steps=min(6, s.steps_left)))