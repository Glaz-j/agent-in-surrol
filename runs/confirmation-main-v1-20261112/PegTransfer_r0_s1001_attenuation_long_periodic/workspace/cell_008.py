if not s.terminated and (not s.truncated) and s.holding and (s.steps_left > 6):
    unit = 0.01 * s.world_scale
    placement = s.place_point
    target = [placement[0], placement[1], s.tip_pos[2]]
    print(robo.move_to(target, gripper=-1, step_clip=0.8 * unit, max_steps=s.steps_left - 6))