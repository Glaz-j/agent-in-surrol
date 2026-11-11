s = robo.state()
print('Live checkpoint:', s)
u = 0.01 * s.world_scale
g = tuple(s.grasp_point)
high = g[2] + 3.5 * u