print('Close', pl_grip(True, steps=4))
print('Lift', pl_move([g[0], g[1], high], gripper=-1, max_steps=12))
print(pl_observe())
ev_snapshot(3)