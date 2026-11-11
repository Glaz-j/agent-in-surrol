if not s1.terminated and (not s1.truncated):
    if np.linalg.norm(np.array(s1.tip_pos) - source_grasp) > 0.02 * u:
        print(robo.move_to(source_grasp.tolist(), 1, arm=1, step_clip=0.4 * u, max_steps=3))
    if not robo.state().terminated and (not robo.state().truncated):
        print(robo.set_gripper(True, arm=1, steps=3))
    if not robo.state().terminated and (not robo.state().truncated):
        print(robo.move_to([source_grasp[0], source_grasp[1], carry_z], -1, arm=1, step_clip=0.7 * u, max_steps=6))