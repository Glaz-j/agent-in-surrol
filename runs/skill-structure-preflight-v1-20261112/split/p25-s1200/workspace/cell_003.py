g1 = np.array(robo.state(1).grasp_point)
h1 = g1.copy()
h1[2] += 0.16 * u
sl_call_2ef33ec20d2063b8(h1, u)
sl_call_2ef33ec20d2063b8(g1, u)
sl_call_5ca58fb51d001a95()
print(robo.state(1))