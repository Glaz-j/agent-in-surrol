live = pl_observe(0)
grab0 = np.array(live.grasp_point)
if pl_clock[0] >= 6:
    if True:
        live = pl_observe(0)
        grab0 = np.array(live.grasp_point)
print(pl_move([grab0[0], grab0[1], 3.725], 1, arm=0, target_yaw=live.object_yaw + math.pi, step_clip=0.05, max_steps=3))
if pl_clock[0] >= 6:
    if True:
        live = pl_observe(0)
        grab0 = np.array(live.grasp_point)
print(pl_move(grab0.tolist(), 1, arm=0, step_clip=0.02, max_steps=3))
print(pl_grip(True, arm=0, steps=3))
print(pl_grip(False, arm=1, steps=2))
print(pl_observe(0))
print(pl_observe(1))