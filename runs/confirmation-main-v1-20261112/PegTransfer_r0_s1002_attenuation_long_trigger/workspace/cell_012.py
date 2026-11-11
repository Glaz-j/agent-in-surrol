if not s.terminated and (not s.truncated) and s.holding:
    p = np.array(s.place_point, dtype=float)
    print('Transport:', robo.move_to([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=min(8, max(1, s.steps_left - 6))))