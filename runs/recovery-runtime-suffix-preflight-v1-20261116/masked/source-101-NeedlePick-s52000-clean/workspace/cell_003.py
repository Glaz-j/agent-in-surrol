print('Descend', pl_move(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.3 * u, max_steps=12, continuation=(False, ())))
print('Close', pl_grip(True, steps=4))
print('Lift', pl_move([g[0], g[1], high], gripper=-1, max_steps=12, continuation=(False, ())))
print(pl_observe())