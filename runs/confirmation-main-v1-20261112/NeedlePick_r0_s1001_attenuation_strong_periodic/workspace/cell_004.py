if not s.terminated and (not s.truncated):
    if not s.holding:
        error = np.linalg.norm(np.array(s.tip_pos) - np.array(g))
        if error > 0.02 * u:
            print('Align:', robo.move_to(g, gripper=1, target_yaw=s.object_yaw, step_clip=0.3 * u, max_steps=min(6, s.steps_left)))
        s = robo.state()
        if not s.terminated and (not s.truncated):
            print('Close:', robo.set_gripper(True, steps=min(4, s.steps_left)))
        s = robo.state()
        if not s.terminated and (not s.truncated):
            print('Lift:', robo.move_to([g[0], g[1], high], gripper=-1, step_clip=0.4 * u, max_steps=min(12, s.steps_left)))