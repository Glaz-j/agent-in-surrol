if not s.terminated and (not s.truncated) and s.holding:
    goal = list(s.desired_goal)
    print('Transport:', robo.move_to([goal[0], goal[1], high], gripper=-1, step_clip=0.7 * u, max_steps=min(10, s.steps_left)))