print('Transport', pl_move([goal[0], goal[1], high], gripper=-1, step_clip=0.8 * u, max_steps=8 + 3))
print(pl_observe())
ev_snapshot(2)