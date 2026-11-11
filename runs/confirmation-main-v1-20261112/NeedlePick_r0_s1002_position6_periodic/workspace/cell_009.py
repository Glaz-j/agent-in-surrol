if not s.terminated and (not s.truncated) and s.holding:
    offset = np.array(s.achieved_goal) - np.array(s.tip_pos)
    target = np.array(s.desired_goal) - offset
    print('Translate:', robo.move_to([float(target[0]), float(target[1]), float(s.tip_pos[2])], gripper=-1, step_clip=0.4 * u, max_steps=min(8, s.steps_left)))