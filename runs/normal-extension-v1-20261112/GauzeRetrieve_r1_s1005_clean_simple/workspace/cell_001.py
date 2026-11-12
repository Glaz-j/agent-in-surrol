s = robo.state()
print(s)
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
goal = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover ~9, descent ~9, close 4, lift ~9, transport ~4, goal ~3 steps; total ~38.')
print(robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1, step_clip=min(0.01 * robo.world_scale, 0.8 * u * 1.3), max_steps=12))