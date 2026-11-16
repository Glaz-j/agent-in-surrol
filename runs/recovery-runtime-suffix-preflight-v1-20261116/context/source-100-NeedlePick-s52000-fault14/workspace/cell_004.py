print('transport', pl_move([goal[0], goal[1], g[2] + 3.5 * u], gripper=-1, step_clip=0.8 * u, max_steps=6, continuation=(True, ((0, 0, None, None, None, False),))))
print(pl_observe())