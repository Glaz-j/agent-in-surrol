g1 = np.array(robo.state(1).grasp_point)
hover = g1.copy()
hover[2] += 0.16 * u
sl_call_2ef33ec20d2063b8(hover, u)
sl_call_2ef33ec20d2063b8(g1, u)
sl_call_5ca58fb51d001a95()
print(robo.state(1))