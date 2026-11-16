print(pl_move(g1.tolist(), 1, arm=1, step_clip=0.025, max_steps=6, continuation=(False, ())))
print(pl_grip(True, arm=1, steps=3))
print(pl_move([g1[0], g1[1], high], -1, arm=1, step_clip=0.035, max_steps=6, continuation=(False, ())))
print(pl_observe(1))