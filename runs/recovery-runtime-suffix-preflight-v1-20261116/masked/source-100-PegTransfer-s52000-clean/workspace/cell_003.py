print(pl_move(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.3 * u, max_steps=12, continuation=(False, ())))
print(pl_grip(True, steps=4))
print(pl_move([g[0], g[1], high], gripper=-1, max_steps=12, continuation=(False, ())))
print(pl_observe())