if not s.success and (not s.truncated) and s.holding and (s.steps_left > 0):
    u = 0.01 * s.world_scale
    target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
    print('Transport:', robo.move_to(target.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=min(12, s.steps_left)))