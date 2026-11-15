print('Close', pl_grip(True, steps=4))
high = g[2] + 3.5 * u
print('Lift', pl_move([g[0], g[1], high], gripper=-1, max_steps=12))
print(pl_observe())
ev_snapshot(2)