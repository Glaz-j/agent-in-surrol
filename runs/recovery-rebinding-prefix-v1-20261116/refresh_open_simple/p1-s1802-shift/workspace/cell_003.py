if pl_clock[0] >= 6:
    if True:
        s = pl_observe()
        u = 0.01 * s.world_scale
        g = np.array(s.grasp_point)
        yaw = s.object_yaw + math.pi
print(pl_move(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.3 * u, max_steps=10))
print(pl_grip(True, steps=4))
if pl_clock[0] >= 6:
    if False:
        s = pl_observe()
        u = 0.01 * s.world_scale
        g = np.array(s.grasp_point)
        high = g[2] + 3.5 * u
print(pl_move([g[0], g[1], high], gripper=-1, max_steps=10))
print(pl_observe())