if not s.terminated and (not s.truncated):
    if np.linalg.norm(np.array(s.tip_pos) - np.array(g)) > 0.02 * u:
        print(robo.move_to(g, gripper=1, step_clip=0.3 * u, max_steps=min(5, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        print(robo.set_gripper(True, steps=min(4, s.steps_left)))