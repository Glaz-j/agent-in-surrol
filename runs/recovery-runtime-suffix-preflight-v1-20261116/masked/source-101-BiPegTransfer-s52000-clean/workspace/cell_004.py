print('descend', pl_move(g1.tolist(), 1, arm=1, step_clip=0.025, max_steps=6, continuation=(False, ())))
print('close', pl_grip(True, arm=1, steps=3))
print('lift', pl_move((g1 + np.array([0, 0, 0.15])).tolist(), -1, arm=1, step_clip=0.025, max_steps=7, continuation=(False, ())))
print(pl_observe(1))