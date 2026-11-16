print(pl_move(handoff1.tolist(), -1, arm=1, step_clip=0.035, max_steps=6, continuation=(False, ())))
print(pl_observe(0))
print(pl_observe(1))