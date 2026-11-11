if s0.holding and (not s0.terminated) and (not s0.truncated):
    print(robo.set_gripper(False, arm=0, steps=min(6, s0.steps_left)))