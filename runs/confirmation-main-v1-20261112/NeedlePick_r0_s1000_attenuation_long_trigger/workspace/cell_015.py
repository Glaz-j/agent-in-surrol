for attempt in range(2):
    s = robo.state()
    if s.terminated or s.truncated or (not s.holding):
        break
    target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
    print('Goal transport:', robo.move_to(target.tolist(), gripper=-1, step_clip=0.8 * u, max_steps=min(7, s.steps_left)))