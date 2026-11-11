s = robo.state()
print(s)
g = np.array(s.grasp_point)
goal = np.array(s.place_point)
u = 0.01 * s.world_scale
print('Plan: hover ~10, descent ~9, close 4, lift ~9, transport ~8, final ~3; under 50 steps.')
print(robo.move_to(g + [0, 0, 2.5 * u], gripper=1, step_clip=min(0.01 * robo.world_scale, 0.8 * u * 1.3), max_steps=13))