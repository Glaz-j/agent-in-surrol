if s.holding and (not s.terminated) and (not s.truncated):
    p = s.place_point
    transport_budget = max(1, s.steps_left - 6)
    r = robo.move_to([p[0], p[1], float(high)], gripper=-1, step_clip=u, max_steps=transport_budget)
    print('Transport', r)
    s = robo.state()
    if r.reached and (not s.terminated) and (not s.truncated):
        print('Release and settle', robo.set_gripper(False, steps=min(6, s.steps_left)))