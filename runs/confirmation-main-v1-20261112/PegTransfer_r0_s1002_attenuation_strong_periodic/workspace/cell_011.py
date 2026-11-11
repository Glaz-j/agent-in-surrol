if s.holding and (not s.terminated) and (not s.truncated):
    p = list(s.place_point)
    print(robo.move_to([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=min(9, max(1, s.steps_left - 6))))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        error_xy = np.linalg.norm(np.array(s.tip_pos[:2]) - np.array(p[:2]))
        if error_xy < 0.15 * u:
            print(robo.set_gripper(False, steps=min(6, s.steps_left)))