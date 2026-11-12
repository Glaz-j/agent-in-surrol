target = robo.state(1).place_point
print('Deliver with arm 1', target)
print(sl_call_24c7ec86a06a8ada(arg0=target, arg1=-1, arg2=1, arg6=0.5 * u, arg7=12, arg3=None, arg4=None, arg5=None)[0])
print(robo.state(1))