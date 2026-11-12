u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
p1[2] += 0.16 * u
print('handoff travel', p0, p1)
sl_call_b6765379a4d6bc9d(p0, p1, u)
print(robo.state(0))
print(robo.state(1))