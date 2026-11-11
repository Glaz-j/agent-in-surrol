if receiver_ready and (not robo.state().terminated) and (not robo.state().truncated):
    print(robo.set_gripper(True, arm=0, steps=3))
    if not robo.state().terminated and (not robo.state().truncated):
        print(robo.set_gripper(False, arm=1, steps=2))
    s1 = robo.state(arm=1)
    if not s1.terminated and (not s1.truncated):
        print(robo.move_to([s1.tip_pos[0], s1.tip_pos[1], ceiling], 1, arm=1, step_clip=u, max_steps=3))