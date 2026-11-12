g1 = np.array(robo.state(1).grasp_point)
hover, = sl_call_a9bf1412c93efbe5(g1, u, 2, 0.16, 1, 1, 6, 0.5, 3)
sl_call_e3e0910731660c2d(g1, u, 1, 1, 6, 0.5, 3, 1, 4)
print(robo.state(1))