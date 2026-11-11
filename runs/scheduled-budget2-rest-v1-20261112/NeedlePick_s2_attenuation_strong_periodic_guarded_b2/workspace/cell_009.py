if not s.terminated and (not s.truncated) and s.holding:
    target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
    print('Deliver:', robo.move_to(target.tolist(), gripper=-1, step_clip=0.6 * u, max_steps=min(10, s.steps_left)))