u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
p1[2] += 0.16 * u
print('handoff travel', p0, p1)
print(sl_call_42aea6d81085a710(arg0=p0.tolist(), arg1=-1, arg2=p1.tolist(), arg3=1, arg4=-math.pi / 6, arg5=-math.pi / 6, arg7=0.5 * u, arg8=15, arg6=None)[0])
print(robo.state(0))
print(robo.state(1))