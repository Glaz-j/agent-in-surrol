if not s.terminated and (not s.truncated) and s.holding:
    p = s.place_point
    error = math.hypot(s.tip_pos[0] - p[0], s.tip_pos[1] - p[1])
    if error > 0.001:
        print(robo.move_to([p[0], p[1], s.tip_pos[2]], gripper=-1, step_clip=0.4 * 0.01 * s.world_scale, max_steps=min(4, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated) and s.holding:
        p = s.place_point
        error = math.hypot(s.tip_pos[0] - p[0], s.tip_pos[1] - p[1])
        if error < 0.005:
            print(robo.set_gripper(False, steps=min(6, s.steps_left)))