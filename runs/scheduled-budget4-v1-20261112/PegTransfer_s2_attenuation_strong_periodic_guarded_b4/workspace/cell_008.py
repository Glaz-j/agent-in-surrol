if not (s.terminated or s.truncated) and s.holding:
    p = s.place_point or s.desired_goal
    target = [p[0], p[1], s.tip_pos[2]]
    budget = max(1, s.steps_left - 5)
    result = robo.move_to(target, gripper=-1, step_clip=0.01 * s.world_scale, max_steps=budget)
    print('Transport:', result)
else:
    print('No transport: episode ended or object not held.')