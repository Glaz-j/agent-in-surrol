s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
high = float(g[2] + 3.5 * u)