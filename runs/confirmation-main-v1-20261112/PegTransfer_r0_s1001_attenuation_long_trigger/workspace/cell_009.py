if s.holding and (not s.terminated) and (not s.truncated):
    p = list(s.place_point)
    transport = robo.move_to([p[0], p[1], high], gripper=-1, step_clip=1.0 * u, max_steps=min(10, max(1, s.steps_left - 6)))
    print('Transport:', transport)
    transport_ok = transport.reached