if not s.terminated and (not s.truncated):
    g = np.array(s.grasp_point)
    high = float(g[2] + 3.5 * u)
    if not s.holding:
        if np.linalg.norm(np.array(s.tip_pos) - g) > 0.02 * u:
            print('Align grasp:', robo.move_to(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.3 * u, max_steps=min(8, s.steps_left)))
        s = robo.state()
        if not s.terminated and (not s.truncated):
            print('Close:', robo.set_gripper(True, steps=min(4, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        print('Lift:', robo.move_to([s.tip_pos[0], s.tip_pos[1], high], gripper=-1, step_clip=0.4 * u, max_steps=min(12, s.steps_left)))