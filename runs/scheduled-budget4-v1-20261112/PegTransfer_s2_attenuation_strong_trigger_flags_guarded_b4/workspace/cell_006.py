if s.holding and (not (s.terminated or s.truncated)):
    p = s.place_point
    transport_budget = min(13, max(1, s.steps_left - 5))
    r = robo.move_to([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=transport_budget)
    print('Transport:', r)
    s = robo.state()
    if r.reached and (not (s.terminated or s.truncated)):
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))