print('Descend', pl_move(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.3 * u, max_steps=12))
ev_snapshot(1)