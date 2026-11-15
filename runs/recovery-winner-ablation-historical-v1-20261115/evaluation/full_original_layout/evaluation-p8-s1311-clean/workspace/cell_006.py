print(pl_move([g1[0], -0.025, high], -1, arm=1, step_clip=0.035, max_steps=8))
print(pl_observe(0))
print(pl_observe(1))
ev_snapshot(3)