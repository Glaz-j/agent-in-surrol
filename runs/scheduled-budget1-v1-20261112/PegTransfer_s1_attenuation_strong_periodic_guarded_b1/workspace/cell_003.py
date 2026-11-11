s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
grasp_start = tuple(s.grasp_point)
transport_z = grasp_start[2] + 3.5 * u