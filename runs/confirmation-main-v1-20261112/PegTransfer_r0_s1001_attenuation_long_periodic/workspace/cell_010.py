if not s.terminated and (not s.truncated) and s.holding:
    placement = s.place_point
    error = ((s.tip_pos[0] - placement[0]) ** 2 + (s.tip_pos[1] - placement[1]) ** 2) ** 0.5
    if error > 0.003 and s.steps_left > 6:
        print(robo.move_to([placement[0], placement[1], s.tip_pos[2]], gripper=-1, step_clip=0.008 * s.world_scale, max_steps=s.steps_left - 6))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        placement = s.place_point
        error = ((s.tip_pos[0] - placement[0]) ** 2 + (s.tip_pos[1] - placement[1]) ** 2) ** 0.5
        if error < 0.01:
            print(robo.set_gripper(False, steps=min(6, s.steps_left)))