sl_call_725664e23270327a()
r0 = np.array(robo.state(0).tip_pos)
r0[0] -= 0.075
sl_call_b3f832c00cb77797(r0, u)
print(robo.state(0))
print(robo.state(1))