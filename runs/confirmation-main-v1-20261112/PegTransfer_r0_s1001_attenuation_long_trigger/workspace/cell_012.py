if transport_ok and (not s.terminated) and (not s.truncated):
    print('Release:', robo.set_gripper(False, steps=min(6, s.steps_left)))