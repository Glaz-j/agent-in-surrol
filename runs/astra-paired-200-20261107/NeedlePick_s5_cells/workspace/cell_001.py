s = robo.state()
print(s)
u = .01*s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.desired_goal)
yaw = s.object_yaw
print('Plan: hover/align ~8 steps, descend ~9, close 4, lift ~9, goal correction ~2; within 50.')
print(robo.move_to([g[0],g[1],g[2]+2.5*u], gripper=1, target_yaw=yaw, step_clip=.8*u, max_steps=12))