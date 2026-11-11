if not s.terminated and (not s.truncated):
    if np.linalg.norm(np.array(s.tip_pos) - np.array(g)) > 0.001:
        print(robo.move_to(g, gripper=1, step_clip=0.4 * u, max_steps=3))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        print(robo.set_gripper(True, steps=min(4, s.steps_left)))