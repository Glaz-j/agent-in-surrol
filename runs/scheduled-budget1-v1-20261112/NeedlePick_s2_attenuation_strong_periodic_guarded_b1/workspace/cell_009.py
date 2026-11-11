if not (s.terminated or s.truncated) and s.holding:
    goal = np.array(s.desired_goal, dtype=float)
    print('Transport:', robo.move_to([goal[0], goal[1], high], gripper=-1, step_clip=0.8 * u, max_steps=min(7, s.steps_left)))
    s = robo.state()
    if not (s.terminated or s.truncated) and s.holding:
        corrected = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
        print('Goal correction:', robo.move_to(corrected.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=min(6, s.steps_left)))