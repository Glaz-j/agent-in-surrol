print(sl_call_8ec1f2bacad6e69f(arg0=False, arg1=0, arg2=2)[0])
ret = np.array(robo.state(0).tip_pos) + [-0.075, 0, 0]
print(sl_call_24c7ec86a06a8ada(arg0=ret.tolist(), arg1=1, arg2=0, arg6=0.025, arg7=4, arg3=None, arg4=None, arg5=None)[0])
print(robo.state(0))
print(robo.state(1))