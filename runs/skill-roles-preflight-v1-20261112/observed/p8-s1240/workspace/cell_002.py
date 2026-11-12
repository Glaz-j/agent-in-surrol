u = 0.05
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
hover1 = g1 + np.array([0, 0, 0.1])
hover0 = [s0.grasp_point[0], 0.016, 3.725]
print(sl_call_42aea6d81085a710(arg0=hover0, arg1=1, arg2=hover1, arg3=1, arg4=s0.object_yaw + math.pi, arg5=s1.object_yaw, arg7=0.05, arg8=8, arg6=None)[0])