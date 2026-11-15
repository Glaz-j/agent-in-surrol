if pl_clock[0] >= 6:
    if False:
        s1 = pl_observe(1)
        g1 = np.array(s1.grasp_point)
        high = g1[2] + 3 * u
        handoff1 = np.array([g1[0], -0.025, high])
print(pl_move(handoff1.tolist(), -1, arm=1, step_clip=0.035, max_steps=8))
print(pl_observe(0))
print(pl_observe(1))