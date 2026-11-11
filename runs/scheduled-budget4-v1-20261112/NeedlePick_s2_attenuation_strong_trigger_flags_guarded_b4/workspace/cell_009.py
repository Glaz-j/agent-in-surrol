if not (s.terminated or s.truncated) and s.holding:
    target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
    target[2] = s.tip_pos[2]
    print('High transport:', robo.move_to(target.tolist(), gripper=-1, step_clip=0.8 * u, max_steps=min(8, s.steps_left)))
    s = robo.state()
    if not (s.terminated or s.truncated) and s.holding:
        target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
        print('Goal correction:', robo.move_to(target.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=min(8, s.steps_left)))
else:
    print('Transport skipped: episode ended or lift did not establish a grasp.')