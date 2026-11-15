s = pl_observe()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
dest = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover ~9 steps, descend ~9, close 4, lift ~9, transfer ~6, goal ~3; under 50.')
print(pl_move([g[0], g[1], g[2] + 2.5 * u], gripper=1, step_clip=0.8 * u, max_steps=12))
ev_snapshot(0)