sl_call_725664e23270327a()
r0 = np.array(robo.state(0).tip_pos)
r0[0] -= 0.1
sl_call_4773c98e127bc412(r0, u)
print(robo.state(0))
print(robo.state(1))