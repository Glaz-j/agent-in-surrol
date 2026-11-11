if ready and s1.holding and (not s0.terminated) and (not s0.truncated):
    print(robo.set_gripper(True, arm=0, steps=min(3, s0.steps_left)))
    s0 = robo.state(0)
    if not s0.terminated and (not s0.truncated):
        print(robo.set_gripper(False, arm=1, steps=min(2, s0.steps_left)))