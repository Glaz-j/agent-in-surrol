if not s.terminated and (not s.truncated) and s.holding:
    u = 0.01 * s.world_scale
    target = [s.desired_goal[0], s.desired_goal[1], s.tip_pos[2]]
    result = robo.move_to(target, gripper=-1, step_clip=0.7 * u, max_steps=min(10, s.steps_left))
    print('Transport:', result)