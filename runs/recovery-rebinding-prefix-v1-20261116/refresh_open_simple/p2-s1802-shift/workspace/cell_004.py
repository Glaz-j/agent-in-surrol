if pl_clock[0] >= 6:
    if True:
        s1 = pl_observe(1)
        g1 = np.array(s1.grasp_point)
        yaw1 = s1.object_yaw
print(pl_move(g1.tolist(), 1, arm=1, target_yaw=yaw1, step_clip=0.025, max_steps=5))
print(pl_grip(True, arm=1, steps=3))
if pl_clock[0] >= 6:
    if False:
        s1 = pl_observe(1)
        g1 = np.array(s1.grasp_point)
        high = g1[2] + 3 * u
print(pl_move([g1[0], g1[1], high], -1, arm=1, step_clip=0.025, max_steps=7))
print(pl_observe(1))