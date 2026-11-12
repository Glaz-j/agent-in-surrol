if budget[1]:
    pair = robo.move_to_both(hover0, 1, hover1, 1, target_angle0=s0.object_yaw+math.pi, target_angle1=s1.object_yaw, step_clip=u, max_steps=min(8, budget[0]))
    record(pair.first)
move(g1, 1, 1, 0.5*u, 6)
jaws(True, 1, 3)
move([g1[0], g1[1], high], -1, 1, 0.7*u, 6)
move([g1[0], handoff_y, high], -1, 1, 0.7*u, 8)