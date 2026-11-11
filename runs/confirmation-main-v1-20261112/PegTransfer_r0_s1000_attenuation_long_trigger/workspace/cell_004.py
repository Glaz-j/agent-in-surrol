if not s.terminated and (not s.truncated) and (np.linalg.norm(np.array(s.tip_pos) - g) <= 0.025 * u):
    print('Close:', robo.set_gripper(True, steps=min(4, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        print('Lift:', robo.move_to([g[0], g[1], high], gripper=-1, step_clip=0.6 * u, max_steps=min(9, s.steps_left)))