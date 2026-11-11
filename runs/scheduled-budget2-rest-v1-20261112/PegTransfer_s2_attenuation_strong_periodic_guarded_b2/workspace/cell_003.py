s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
g = tuple(s.grasp_point)
transport_z = g[2] + 3.5 * u