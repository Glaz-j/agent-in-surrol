if not s.terminated and (not s.truncated) and s.holding:
    goal = np.array(s.desired_goal)
    offset = np.array(s.achieved_goal) - np.array(s.tip_pos)
    target = goal - offset
    print('Transport:', robo.move_to([float(target[0]), float(target[1]), high], gripper=-1, step_clip=0.7 * u, max_steps=min(8, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated) and s.holding:
        target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
        print('Goal correction:', robo.move_to(target.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=min(8, s.steps_left)))