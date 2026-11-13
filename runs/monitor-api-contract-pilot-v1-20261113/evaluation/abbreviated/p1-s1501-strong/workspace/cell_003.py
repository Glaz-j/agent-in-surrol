print(pl_move(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.4 * u, max_steps=10))
print(pl_grip(True, steps=4))
ev_snapshot(1)