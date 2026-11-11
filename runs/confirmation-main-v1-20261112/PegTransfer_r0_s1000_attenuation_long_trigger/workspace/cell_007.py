if not s.terminated and (not s.truncated) and s.holding and (s.steps_left > 5):
    p = np.array(s.place_point)
    target = [p[0], p[1], high]
    print('Transport:', robo.move_to(target, gripper=-1, step_clip=u, max_steps=s.steps_left - 5))
    s = robo.state()
    horizontal_error = np.linalg.norm(np.array(s.tip_pos[:2]) - p[:2])
    if not s.terminated and (not s.truncated) and (horizontal_error <= 0.08 * u):
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))