handoff = np.array(pl_observe(0).grasp_point)
hov = handoff.copy()
hov[2] = 3.725
print('correct hover', pl_move(hov.tolist(), 1, arm=0, step_clip=0.05, max_steps=2, continuation=(True, ((1, 0, 1, None, 3, False), (3, 0, -1, None, 3, False), (3, 1, 1, None, 2, False), (0, 0, None, None, None, False), (0, 1, None, None, None, False), (0, 1, None, None, None, False), (1, 1, 1, None, 2, False), (0, 0, None, None, None, False), (1, 0, -1, None, 8, False), (0, 0, None, None, None, False), (3, 0, 1, None, 6, False), (0, 0, None, None, None, False)))))
print('receive descend', pl_move(handoff.tolist(), 1, arm=0, step_clip=0.02, max_steps=3, continuation=(True, ((3, 0, -1, None, 3, False), (3, 1, 1, None, 2, False), (0, 0, None, None, None, False), (0, 1, None, None, None, False), (0, 1, None, None, None, False), (1, 1, 1, None, 2, False), (0, 0, None, None, None, False), (1, 0, -1, None, 8, False), (0, 0, None, None, None, False), (3, 0, 1, None, 6, False), (0, 0, None, None, None, False)))))
print('receive close', pl_grip(True, arm=0, steps=3))
print('donor open', pl_grip(False, arm=1, steps=2))
print(pl_observe(0))
print(pl_observe(1))