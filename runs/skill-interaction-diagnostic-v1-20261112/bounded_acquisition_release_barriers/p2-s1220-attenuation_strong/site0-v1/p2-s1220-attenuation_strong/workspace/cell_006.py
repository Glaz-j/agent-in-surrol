p1 = robo.state(1).tip_pos
sl_call_b11fb0b767622873(p1, 0, 1, 3.725, 1, 1, 0.04, 2)
p = robo.state(0).place_point
sl_call_677bfd7f35c6b170(p, 0, 1, 3.69066, 1, 0, 0.035, 5)
print(robo.state(0))
sl_call_ea5bd3a408ed6e64(0, 6)
print(robo.state(0))