if not s.terminated and (not s.truncated) and s.holding and (s.steps_left > 6):
    p = s.place_point
    print('Transport:', robo.move_to([p[0], p[1], transport_z], gripper=-1, step_clip=u, max_steps=s.steps_left - 6))