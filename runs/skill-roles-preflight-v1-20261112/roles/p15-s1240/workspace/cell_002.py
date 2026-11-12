s0 = robo.state(0)
s1 = robo.state(1)
u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
print('Handoff alignment; estimated 11 steps, then descend/close/release and delivery ~20 more.')
print(sl_call_42aea6d81085a710(arg0=p0.tolist(), arg1=-1, arg2=(p1 + [0, 0, 0.16 * u]).tolist(), arg3=1, arg4=-math.pi / 6, arg5=-math.pi / 6, arg7=0.5 * u, arg8=14, arg6=None)[0])
print(robo.state(0))
print(robo.state(1))