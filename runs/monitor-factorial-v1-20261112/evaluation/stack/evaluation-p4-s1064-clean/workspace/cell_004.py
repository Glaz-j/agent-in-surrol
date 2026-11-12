print('Transport', pl_move([dest[0], dest[1], high], gripper=-1, step_clip=0.8 * u, max_steps=10))
if not robo.done:
    print('Goal', pl_move(dest.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=8 + 3))
print(pl_observe())
ev_snapshot(2)