p = pl_observe().place_point
if pl_clock[0] >= 6:
    if False:
        s = pl_observe()
        u = 0.01 * s.world_scale
        g = np.array(s.grasp_point)
        high = g[2] + 3.5 * u
        p = pl_observe().place_point
print(pl_move([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=9))
if not robo.done:
    print(pl_grip(False, steps=6))
print(pl_observe())