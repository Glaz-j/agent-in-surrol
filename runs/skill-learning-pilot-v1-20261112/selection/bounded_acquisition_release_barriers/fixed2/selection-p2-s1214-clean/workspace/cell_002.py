u = 0.05
g0 = np.array(s0.grasp_point)
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
handoff1 = np.array([g1[0], -0.025, high])
hover0 = g0 + (handoff1 - g1)
hover0[2] = 3.725
hover1 = g1 + np.array([0, 0, 0.08])
yaw0 = s0.object_yaw + math.pi
yaw1, = sl_call_cafe242872682529(s1, hover0, hover1, handoff1, yaw0, 'plan', 1, 1, 0.05, 9)
print(robo.state(1))