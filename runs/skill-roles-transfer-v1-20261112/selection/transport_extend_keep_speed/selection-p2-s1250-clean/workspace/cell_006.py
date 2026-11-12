p1 = robo.state(1).tip_pos
print(sl_call_24c7ec86a06a8ada(arg0=[p1[0], p1[1], 3.725], arg1=1, arg2=1, arg6=0.04, arg7=2, arg3=None, arg4=None, arg5=None)[0])
p = robo.state(0).place_point
print(sl_call_24c7ec86a06a8ada(arg0=[p[0], p[1], 3.69066], arg1=-1, arg2=0, arg6=0.035, arg7=5, arg3=None, arg4=None, arg5=None)[0])
print(robo.state(0))
print(sl_call_8ec1f2bacad6e69f(arg0=False, arg1=0, arg2=6)[0])
print(robo.state(0))