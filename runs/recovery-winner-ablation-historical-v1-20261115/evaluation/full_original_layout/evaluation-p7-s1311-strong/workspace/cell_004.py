g1 = np.array(pl_observe(1).grasp_point)
hover = g1.copy()
hover[2] += 0.16 * u
print(pl_move(hover.tolist(), 1, arm=1, target_pitch=-math.pi / 6, step_clip=0.5 * u, max_steps=3))
print(pl_move(g1.tolist(), 1, arm=1, target_pitch=-math.pi / 6, step_clip=0.5 * u, max_steps=3))
print(pl_grip(True, arm=1, steps=4))
print(pl_observe(1))
ev_snapshot(2)