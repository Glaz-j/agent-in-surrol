s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
pickup = tuple(s.grasp_point)
carry_z = pickup[2] + 3.5 * u