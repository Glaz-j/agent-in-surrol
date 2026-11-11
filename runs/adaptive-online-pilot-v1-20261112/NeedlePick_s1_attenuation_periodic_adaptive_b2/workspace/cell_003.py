s = robo.state()
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
high = g[2] + 3.5*u
print('Lift:', robo.move_to([g[0],g[1],high], gripper=-1, max_steps=12))
print(robo.state())