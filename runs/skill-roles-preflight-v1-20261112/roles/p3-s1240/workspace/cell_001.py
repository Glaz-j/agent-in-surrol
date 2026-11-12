

def sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return (robo.move_to(xyz=arg0, gripper=arg1, arm=arg2, target_yaw=arg3, target_pitch=arg4, tol=arg5, step_clip=arg6, max_steps=arg7),)

def sl_call_24c7ec86a06a8ada(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

s = robo.state()
print(s)
print(sl_call_24c7ec86a06a8ada(arg0=s.desired_goal, arg1=1.0, arg6=0.05, arg7=15, arg2=0, arg3=None, arg4=None, arg5=None)[0])
print(robo.state())