if not s.terminated and (not s.truncated) and s.holding:
    unit = 0.01 * s.world_scale
    destination = s.place_point if s.place_point is not None else s.desired_goal
    transport_height = s.tip_pos[2]
    budget = min(15, s.steps_left - 6)
    if budget > 0:
        result = robo.move_to([destination[0], destination[1], transport_height], gripper=-1, step_clip=0.8 * unit, max_steps=budget)
        print(result)