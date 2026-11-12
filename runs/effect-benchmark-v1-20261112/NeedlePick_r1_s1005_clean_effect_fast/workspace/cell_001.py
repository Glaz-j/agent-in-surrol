s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.desired_goal)
print('Plan: hover and align ~8 steps, descend ~9, close 4, lift ~9, goal ~3; total ~33.')
print(robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1, target_yaw=s.object_yaw, step_clip=min(0.01 * robo.world_scale, 0.8 * u * 1.3), max_steps=12))