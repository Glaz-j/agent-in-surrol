if not s.terminated and (not s.truncated) and s.holding and (s.steps_left > 3):
    destination = s.place_point or s.desired_goal
    target = [destination[0], destination[1], s.tip_pos[2]]
    print('Transport:', robo.move_to(target, gripper=-1, step_clip=0.01 * s.world_scale, tol=0.003, max_steps=s.steps_left - 3))