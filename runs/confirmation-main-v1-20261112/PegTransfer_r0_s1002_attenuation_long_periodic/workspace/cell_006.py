s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
carry_z = s.grasp_point[2] + 3.5 * u