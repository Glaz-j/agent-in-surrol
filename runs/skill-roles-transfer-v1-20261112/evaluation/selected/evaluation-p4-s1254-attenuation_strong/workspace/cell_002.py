print('Descend', sl_call_24c7ec86a06a8ada(arg0=g.tolist(), arg1=1, arg3=s.object_yaw, arg6=0.3 * u, arg7=12, arg2=0, arg4=None, arg5=None)[0])
print('Close', sl_call_8ec1f2bacad6e69f(arg0=True, arg2=4, arg1=0)[0])
high = g[2] + 3.5 * u
print('Lift', sl_call_24c7ec86a06a8ada(arg0=[g[0], g[1], high], arg1=-1, arg7=12, arg2=0, arg3=None, arg4=None, arg5=None, arg6=None)[0])
print(robo.state())