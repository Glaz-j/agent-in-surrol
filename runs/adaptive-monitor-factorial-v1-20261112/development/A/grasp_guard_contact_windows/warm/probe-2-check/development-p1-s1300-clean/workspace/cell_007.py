p = pl_observe().place_point
print(pl_move([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=9 + 3))
ev_snapshot(4)