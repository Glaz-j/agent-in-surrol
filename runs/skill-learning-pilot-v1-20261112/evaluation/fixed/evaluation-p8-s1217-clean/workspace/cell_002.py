u = 0.05
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
hover1, hover0 = sl_call_d4b1b9831292431b(g1, s0, s1, 0, 0, 0.1, 0, 0.016, 3.725, 1, 1, 0.05, 8)