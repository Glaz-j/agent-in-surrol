p1 = pl_observe(1).tip_pos
print(pl_move([p1[0], p1[1], 3.725], 1, arm=1, step_clip=0.04, max_steps=2))
ev_snapshot(11)