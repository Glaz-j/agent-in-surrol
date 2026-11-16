s = pl_observe()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover/align ~9, descend ~9, close 4, lift ~9, transport ~7, release 6; total ~44 steps.')
print(pl_move([g[0], g[1], g[2] + 2.5 * u], gripper=1, target_yaw=s.object_yaw, step_clip=0.8 * u, max_steps=12, continuation=(True, ((1, 0, 1, None, 11, False), (3, 0, -1, None, 4, False), (1, 0, -1, None, 11, False), (0, 0, None, None, None, False), (0, 0, None, None, None, False), (1, 0, -1, None, 10, False), (3, 0, 1, None, 6, True), (0, 0, None, None, None, False)))))