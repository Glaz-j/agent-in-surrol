handoff = np.array(pl_observe(0).grasp_point)
hov = handoff.copy()
hov[2] = 3.725
print('correct hover', pl_move(hov.tolist(), 1, arm=0, step_clip=0.05, max_steps=2, continuation=(False, ())))
print('receive descend', pl_move(handoff.tolist(), 1, arm=0, step_clip=0.02, max_steps=3, continuation=(False, ())))
print('receive close', pl_grip(True, arm=0, steps=3))
print('donor open', pl_grip(False, arm=1, steps=2))
print(pl_observe(0))
print(pl_observe(1))