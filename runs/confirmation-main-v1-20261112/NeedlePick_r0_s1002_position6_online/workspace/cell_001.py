s = robo.state()
print(s)
u = 0.01*s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.desired_goal)
yaw = s.object_yaw + math.pi
print('Plan: hover and align ~8 steps, descend ~9, close 4, lift ~9, transfer ~3; total ~33.')
print(robo.move_to((g+[0,0,2.5*u]).tolist(), gripper=1, target_yaw=yaw, step_clip=0.8*u, max_steps=12))