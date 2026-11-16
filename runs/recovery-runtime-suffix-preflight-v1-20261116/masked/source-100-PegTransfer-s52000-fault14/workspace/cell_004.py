place = np.array(pl_observe().place_point)
print(pl_move([place[0], place[1], high], gripper=-1, step_clip=0.8 * u, max_steps=6, continuation=(False, ())))
if not robo.done:
    print(pl_grip(False, steps=6))
print(pl_observe())