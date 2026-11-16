r1 = np.array(pl_observe(1).tip_pos)
r1[2] = 3.724
print(pl_move(r1.tolist(), 1, arm=1, step_clip=0.05, max_steps=3, continuation=(True, ((0, 0, None, None, None, False), (1, 0, -1, None, 6, False), (0, 0, None, None, None, False), (3, 0, 1, None, 6, False), (0, 0, None, None, None, False)))))
p = pl_observe(0).place_point
print(pl_move([p[0], p[1], 3.69023], -1, arm=0, step_clip=0.035, max_steps=6, continuation=(True, ((0, 0, None, None, None, False), (3, 0, 1, None, 6, False), (0, 0, None, None, None, False)))))
print(pl_observe(0))