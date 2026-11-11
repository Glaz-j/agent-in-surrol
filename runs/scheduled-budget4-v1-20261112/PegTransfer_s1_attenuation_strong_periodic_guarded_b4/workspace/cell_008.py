if not s.terminated and (not s.truncated) and s.holding:
    p = s.place_point
    target = [p[0], p[1], s.tip_pos[2]]
    travel_steps = s.steps_left - 4
    if travel_steps > 0:
        print('Transport:', robo.move_to(target, gripper=-1, step_clip=0.01 * s.world_scale, tol=0.002, max_steps=travel_steps))