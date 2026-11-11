if not s.terminated and (not s.truncated) and s.holding and (s.steps_left > 5):
    unit = 0.01 * s.world_scale
    destination = s.place_point
    carry_height = s.tip_pos[2]
    result = robo.move_to([destination[0], destination[1], carry_height], gripper=-1, step_clip=0.8 * unit, max_steps=s.steps_left - 5)
    print('Transport:', result)