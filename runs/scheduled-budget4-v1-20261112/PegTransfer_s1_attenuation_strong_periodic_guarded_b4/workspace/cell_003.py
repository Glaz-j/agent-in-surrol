s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
initial_grasp = tuple(s.grasp_point)
transport_z = initial_grasp[2] + 3.5 * u