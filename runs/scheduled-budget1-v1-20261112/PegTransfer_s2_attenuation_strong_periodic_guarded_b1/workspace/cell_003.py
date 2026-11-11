s_now = robo.state()
print('Checkpoint:', s_now)
u_now = 0.01 * s_now.world_scale
g_now = tuple(s_now.grasp_point)
carry_z = g_now[2] + 3.5 * u_now