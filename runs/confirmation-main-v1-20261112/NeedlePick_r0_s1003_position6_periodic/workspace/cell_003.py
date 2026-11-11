s = robo.state()
print('Live state:', s)
u = 0.01 * s.world_scale
g = list(s.grasp_point)
high = g[2] + 3.5 * u