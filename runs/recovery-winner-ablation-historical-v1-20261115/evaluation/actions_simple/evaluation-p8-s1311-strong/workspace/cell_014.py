r1 = pl_observe(1)
print(pl_move([r1.tip_pos[0], r1.tip_pos[1], 3.725], 1, arm=1, step_clip=0.05, max_steps=2))
s = pl_observe(0)
dest = s.place_point
print(pl_move([dest[0], dest[1], s.tip_pos[2]], -1, arm=0, step_clip=0.035, max_steps=7 + 3))
print(pl_observe(0))
ev_snapshot(7)