s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
place = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('plan hover/descent/close/lift/transport/drop; estimated 45 steps', 'high', high)
print(robo.move_to([g[0], g[1], g[2] + 2.5 * u], 1, target_yaw=yaw, step_clip=min(0.01 * robo.world_scale, 0.8 * u * 1.3), max_steps=16))