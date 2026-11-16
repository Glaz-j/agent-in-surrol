print('Descend', pl_move(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.3 * u, max_steps=12, continuation=(True, ((3, 0, -1, None, 4, False), (1, 0, -1, None, 12, False), (0, 0, None, None, None, False), (1, 0, -1, None, 6, False), (0, 0, None, None, None, False)))))
print('Close', pl_grip(True, steps=4))
print('Lift', pl_move([g[0], g[1], high], gripper=-1, max_steps=12, continuation=(True, ((0, 0, None, None, None, False), (1, 0, -1, None, 6, False), (0, 0, None, None, None, False)))))
print(pl_observe())