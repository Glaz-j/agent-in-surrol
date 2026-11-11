if not s.terminated and (not s.truncated) and s.holding:
    target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
    transport = [float(target[0]), float(target[1]), float(s.tip_pos[2])]
    result = robo.move_to(transport, gripper=-1, step_clip=0.004 * s.world_scale, max_steps=min(15, s.steps_left))
    print('Transport:', result)
elif not s.terminated and (not s.truncated):
    print('No confirmed grasp; transport withheld.')