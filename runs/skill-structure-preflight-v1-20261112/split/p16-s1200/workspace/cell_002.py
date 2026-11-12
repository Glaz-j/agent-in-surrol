u = 0.05
g0 = np.array(s0.grasp_point)
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
handoff_y = -0.025
hover0 = [g0[0], g0[1] + handoff_y - g1[1], 3.725]
hover1 = g1 + np.array([0, 0, 0.1])
a0 = s0.object_yaw + math.pi
a1 = s1.object_yaw
sl_call_f868462342044739(hover0, hover1, a0, a1)
print(robo.state(0))
print(robo.state(1))