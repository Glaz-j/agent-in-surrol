s = robo.state()
print(s)
g = np.array(s.grasp_point); u = 0.01*s.world_scale
p = np.array(s.place_point)
print('Plan: hover ~10 steps, descend ~9, close 4, lift ~9, transport ~5, goal ~3; within 50.')
print(robo.move_to(g + [0,0,2.5*u], gripper=1, step_clip=0.8*u, max_steps=13))