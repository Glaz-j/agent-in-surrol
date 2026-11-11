s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
g = list(s.grasp_point)
high = g[2] + 3.5 * u