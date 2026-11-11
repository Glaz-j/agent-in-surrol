if s.holding and (not s.terminated) and (not s.truncated):
    print(robo.set_gripper(False, arm=0, steps=min(6, s.steps_left)))