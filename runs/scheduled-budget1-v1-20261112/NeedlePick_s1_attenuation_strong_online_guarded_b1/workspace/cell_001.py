s = robo.state()
g = np.array(s.grasp_point)
u = 0.01*s.world_scale
goal = np.array(s.place_point)
print(s)
print('Plan: hover/align ~9 steps, descend ~9, close 4, lift ~9, goal ~2; within 50.')
print(robo.move_to((g+[0,0,2.5*u]).tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.8*u, max_steps=13))