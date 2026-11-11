s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = list(s.grasp_point)
transport_z = g[2] + 3.5 * u