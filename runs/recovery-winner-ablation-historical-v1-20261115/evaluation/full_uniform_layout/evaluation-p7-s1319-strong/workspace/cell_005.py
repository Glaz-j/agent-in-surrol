u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
p1[2] += 0.16 * u
print('handoff travel', p0, p1)
print(pl_both(p0.tolist(), -1, p1.tolist(), 1, target_angle0=-math.pi / 6, target_angle1=-math.pi / 6, step_clip=0.5 * u, max_steps=15))
print(pl_observe(0))
print(pl_observe(1))
ev_snapshot(3)