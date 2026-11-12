p1 = pl_observe(1).tip_pos
print(pl_move([p1[0], p1[1], 3.725], 1, arm=1, step_clip=0.04, max_steps=2))
p = pl_observe(0).place_point
print(pl_move((np.asarray([p[0], p[1], 3.69066]) + (np.clip(np.asarray(pl_observe(arm=0).tip_pos) - np.asarray(pl_observe(arm=0).grasp_point), -0.5 * 0.035, 0.5 * 0.035) * np.asarray([1.0, 1.0, 0.0]) if pl_observe(arm=0).holding else np.zeros(3))).tolist(), -1, arm=0, step_clip=0.035, max_steps=5 + 3))
print(pl_observe(0))
print(pl_grip(False, arm=0, steps=6))
print(pl_observe(0))
ev_snapshot(5)