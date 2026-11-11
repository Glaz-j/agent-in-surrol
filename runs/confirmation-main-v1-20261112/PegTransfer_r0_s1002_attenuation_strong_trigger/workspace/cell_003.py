s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = list(s.grasp_point)
high = g[2] + 3.5 * u
place = list(s.place_point)