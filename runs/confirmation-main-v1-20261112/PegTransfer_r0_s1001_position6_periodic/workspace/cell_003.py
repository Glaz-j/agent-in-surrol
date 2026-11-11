s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
grasp = list(s.grasp_point)
transport_z = grasp[2] + 3.5 * u