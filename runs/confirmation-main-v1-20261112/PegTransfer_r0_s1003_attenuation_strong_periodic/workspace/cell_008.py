if not s.terminated and (not s.truncated) and s.holding and (s.steps_left > 6):
    u = 0.01 * s.world_scale
    p = s.place_point
    target = [p[0], p[1], s.tip_pos[2]]
    result = robo.move_to(target, gripper=-1, step_clip=0.8 * u, max_steps=s.steps_left - 6)
    print('Transport', result)