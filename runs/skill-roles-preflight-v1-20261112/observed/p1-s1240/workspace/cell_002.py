u = 0.05
g0 = np.array(s0.grasp_point)
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
handoff1 = np.array([g1[0], -0.025, high])
hover0 = g0 + (handoff1 - g1)
hover0[2] = 3.725
hover1 = g1 + np.array([0, 0, 0.08])
yaw0 = s0.object_yaw + math.pi
yaw1 = s1.object_yaw
print('plan', hover0, hover1, handoff1)
print(sl_call_42aea6d81085a710(arg0=hover0.tolist(), arg1=1, arg2=hover1.tolist(), arg3=1, arg4=yaw0, arg5=yaw1, arg7=0.05, arg8=9, arg6=None)[0])
print(robo.state(1))