sl_call_725664e23270327a()
ret = np.array(robo.state(0).tip_pos) + [-0.075, 0, 0]
sl_call_2024807ea3469d43(ret)
print(robo.state(0))
print(robo.state(1))