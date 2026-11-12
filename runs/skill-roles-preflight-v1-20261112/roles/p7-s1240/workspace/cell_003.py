g1 = np.array(robo.state(1).grasp_point)
hover = g1.copy()
hover[2] += 0.16 * u
print(sl_call_24c7ec86a06a8ada(arg0=hover.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None)[0])
print(sl_call_24c7ec86a06a8ada(arg0=g1.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None)[0])
print(sl_call_8ec1f2bacad6e69f(arg0=True, arg1=1, arg2=4)[0])
print(robo.state(1))