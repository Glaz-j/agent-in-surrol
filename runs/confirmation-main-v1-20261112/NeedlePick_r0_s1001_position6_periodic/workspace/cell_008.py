if not s.terminated and (not s.truncated) and s.holding:
    unit = 0.01 * s.world_scale
    target = [s.tip_pos[i] + s.desired_goal[i] - s.achieved_goal[i] for i in range(3)]
    target[2] = s.tip_pos[2]
    print('Transport:', robo.move_to(target, gripper=-1, step_clip=0.7 * unit, max_steps=min(8, s.steps_left)))