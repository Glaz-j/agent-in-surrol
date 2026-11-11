s = robo.state()
print('Checkpoint state:', s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point, dtype=float)
high = float(g[2] + 3.5 * u)