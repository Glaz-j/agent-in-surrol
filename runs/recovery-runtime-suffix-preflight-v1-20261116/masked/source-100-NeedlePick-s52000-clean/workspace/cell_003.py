print('descend', pl_move(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.3 * u, max_steps=12, continuation=(False, ())))
print('close', pl_grip(True, steps=4))
print('lift', pl_move((g + [0, 0, 3.5 * u]).tolist(), gripper=-1, max_steps=12, continuation=(False, ())))
print(pl_observe())