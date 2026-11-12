r1 = robo.state(1)
print(sl_call_24c7ec86a06a8ada(arg0=[r1.tip_pos[0], r1.tip_pos[1], 3.725], arg1=1, arg2=1, arg6=0.05, arg7=2, arg3=None, arg4=None, arg5=None)[0])
s = robo.state(0)
dest = s.place_point
print(sl_call_24c7ec86a06a8ada(arg0=[dest[0], dest[1], s.tip_pos[2]], arg1=-1, arg2=0, arg6=0.035, arg7=7, arg3=None, arg4=None, arg5=None)[0])
print(robo.state(0))