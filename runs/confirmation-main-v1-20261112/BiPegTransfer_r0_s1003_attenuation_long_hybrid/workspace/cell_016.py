if s1.holding and (not s0.terminated) and (not s0.truncated):
    handoff = np.array(s0.grasp_point)
    approach = robo.move_to(handoff, 1, arm=0, step_clip=0.5 * u, max_steps=4)
    print(approach)
    s0 = robo.state(0)
    if approach.final_dist < 0.04 * u and (not s0.terminated) and (not s0.truncated):
        print(robo.set_gripper(True, arm=0, steps=3))
        s0 = robo.state(0)
        if not s0.terminated and (not s0.truncated):
            print(robo.set_gripper(False, arm=1, steps=2))