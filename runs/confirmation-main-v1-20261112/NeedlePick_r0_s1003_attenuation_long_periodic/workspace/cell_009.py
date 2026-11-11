if not s.terminated and (not s.truncated) and s.holding:
    offset = np.array(s.achieved_goal) - np.array(s.tip_pos)
    target = np.array(s.desired_goal) - offset
    print('Transport:', robo.move_to(target.tolist(), gripper=-1, step_clip=0.8 * u, max_steps=min(10, s.steps_left)))