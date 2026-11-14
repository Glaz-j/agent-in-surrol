print('Transport', pl_move([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=10 + 3))
if not robo.done:
    print('Release onto peg', pl_grip(False, steps=6))
print(pl_observe())
ev_snapshot(2)