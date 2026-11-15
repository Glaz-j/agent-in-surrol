s = pl_observe()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('Plan: hover and align ~10 steps; descend ~9; close 4; lift ~9; transport ~6; release 6. high=', high)
if pl_clock[0] >= 6:
    if True:
        s = pl_observe()
        u = 0.01 * s.world_scale
        g = np.array(s.grasp_point)
        yaw = s.object_yaw + math.pi
print(pl_move([g[0], g[1], g[2] + 2.5 * u], gripper=1, target_yaw=yaw, step_clip=0.8 * u, max_steps=13))