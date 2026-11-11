if s.holding and (not (s.terminated or s.truncated)):
    p = s.place_point
    travel_budget = max(1, s.steps_left - 6)
    r = robo.move_to([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=travel_budget)
    print('Transport:', r)
    s = robo.state()
    if not (s.terminated or s.truncated) and r.reached:
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))