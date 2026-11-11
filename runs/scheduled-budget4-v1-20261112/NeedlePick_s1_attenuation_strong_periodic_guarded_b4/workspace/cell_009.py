if not (s.terminated or s.truncated) and s.holding:
    goal = np.array(s.desired_goal, dtype=float)
    offset = np.array(s.achieved_goal) - np.array(s.tip_pos)
    target = goal - offset
    print('Deliver:', robo.move_to(target.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=min(8, s.steps_left)))
    s = robo.state()
    if not (s.terminated or s.truncated) and s.holding:
        target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
        print('Correct:', robo.move_to(target.tolist(), gripper=-1, step_clip=0.3 * u, max_steps=min(5, s.steps_left)))