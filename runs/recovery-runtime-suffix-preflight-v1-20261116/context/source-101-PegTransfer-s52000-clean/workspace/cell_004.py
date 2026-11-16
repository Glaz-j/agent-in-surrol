p = np.array(pl_observe().place_point)
print('Transport', pl_move([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=10, continuation=(True, ((3, 0, 1, None, 6, True), (0, 0, None, None, None, False)))))
if not robo.done:
    print('Release', pl_grip(False, steps=6))
print(pl_observe())