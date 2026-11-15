print(pl_grip(False, arm=0, steps=2))
r0 = np.array(pl_observe(0).tip_pos)
r0[0] -= 0.1
print(pl_move(r0.tolist(), 1, arm=0, step_clip=0.5 * u, max_steps=6))
print(pl_observe(0))
print(pl_observe(1))
ev_snapshot(5)