p = pl_observe(0).place_point
print(pl_move([p[0], p[1], 3.69066], -1, arm=0, step_clip=0.035, max_steps=5 + 3))
print(pl_observe(0))
ev_snapshot(12)