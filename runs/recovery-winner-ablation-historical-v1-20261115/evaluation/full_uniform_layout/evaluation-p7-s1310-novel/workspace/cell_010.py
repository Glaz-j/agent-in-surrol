target = pl_observe(1).place_point
print(pl_move(target, -1, arm=1, step_clip=0.5 * u, max_steps=12 + 3))
print(pl_observe(1))
ev_snapshot(6)