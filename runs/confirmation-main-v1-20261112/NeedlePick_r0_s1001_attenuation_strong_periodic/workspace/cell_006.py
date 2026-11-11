if not s.terminated and (not s.truncated) and s.holding and (s.steps_left > 0):
    target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
    transport_z = max(s.tip_pos[2], float(target[2]))
    result = robo.move_to([float(target[0]), float(target[1]), transport_z], gripper=-1, step_clip=0.004 * s.world_scale, max_steps=min(10, s.steps_left))
    print('Transport:', result)