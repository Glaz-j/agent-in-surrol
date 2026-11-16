s = pl_observe()
print(s)
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
high = g[2] + 3.5 * u
place = np.array(s.place_point)
yaw = s.object_yaw
print('Plan: hover/turn ~10 steps, descend ~9, close 4, lift ~9, carry ~3, release 6; high=', high)
print(pl_move([g[0], g[1], g[2] + 2.5 * u], gripper=1, target_yaw=yaw, step_clip=0.8 * u, max_steps=14, continuation=(True, ((1, 0, 1, None, 12, False), (3, 0, -1, None, 4, False), (1, 0, -1, None, 12, False), (0, 0, None, None, None, False), (0, 0, None, None, None, False), (1, 0, -1, None, 6, False), (3, 0, 1, None, 6, True), (0, 0, None, None, None, False)))))