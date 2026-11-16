ret = np.array(pl_observe(1).tip_pos)
ret[2] = 3.725
print('donor retreat upward', pl_move(ret.tolist(), 1, arm=1, step_clip=0.04, max_steps=2, continuation=(True, ((0, 0, None, None, None, False), (1, 0, -1, None, 8, False), (0, 0, None, None, None, False), (3, 0, 1, None, 6, False), (0, 0, None, None, None, False)))))
s = pl_observe(0)
dest = np.array(s.place_point)
dest[2] = s.tip_pos[2]
print('deliver', pl_move(dest.tolist(), -1, arm=0, step_clip=0.035, max_steps=8, continuation=(True, ((0, 0, None, None, None, False), (3, 0, 1, None, 6, False), (0, 0, None, None, None, False)))))
print(pl_observe(0))