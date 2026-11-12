move([g[0], g[1], g[2] + 2.5*u], 1, u, 15, s.object_yaw)
move(g, 1, 0.3*u, 10, s.object_yaw)
jaws(True, 4)
lift = move([g[0], g[1], high], -1, 0.4*u, 10)