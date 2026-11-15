print('Descend', pl_move(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.3 * u, max_steps=12))
print('Close', pl_grip(True, steps=4))
high = g[2] + 3.5 * u
print('Lift', pl_move([g[0], g[1], high], gripper=-1, max_steps=12))
print(pl_observe())
ev_snapshot(1)