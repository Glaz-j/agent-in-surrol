u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
sl_call_8c496e452997bf72(p1, u, p0, 2, 0.16, 'handoff travel', 1, 1, 6, 6, 0.5, 15)
print(robo.state(0))
print(robo.state(1))