u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
p1[2] += 0.16 * u
sl_call_8f42b30facdb345d(p0, p1, u)
print(robo.state(0))
print(robo.state(1))