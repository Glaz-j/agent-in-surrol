if s.holding and (not s.terminated) and (not s.truncated):
    p = np.array(s.place_point, dtype=float)
    carry_budget = max(1, s.steps_left - 5)
    print('Transport:', robo.move_to([float(p[0]), float(p[1]), high], gripper=-1, step_clip=0.8 * u, max_steps=carry_budget))
    s = robo.state()
    if not s.terminated and (not s.truncated) and (np.linalg.norm(np.array(s.tip_pos)[:2] - p[:2]) < 0.008):
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))