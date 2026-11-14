print(pl_move(goal.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=5 + 3))
print(pl_observe())
ev_snapshot(4)