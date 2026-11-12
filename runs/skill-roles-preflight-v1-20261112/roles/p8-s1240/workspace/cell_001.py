

def sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return (robo.move_to(xyz=arg0, gripper=arg1, arm=arg2, target_yaw=arg3, target_pitch=arg4, tol=arg5, step_clip=arg6, max_steps=arg7),)

def sl_call_24c7ec86a06a8ada(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_42aea6d81085a710_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return (robo.move_to_both(xyz0=arg0, gripper0=arg1, xyz1=arg2, gripper1=arg3, target_angle0=arg4, target_angle1=arg5, tol=arg6, step_clip=arg7, max_steps=arg8),)

def sl_call_42aea6d81085a710(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return sl_f_42aea6d81085a710_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_8ec1f2bacad6e69f_v0(arg0, arg1, arg2):
    return (robo.set_gripper(close=arg0, arm=arg1, steps=arg2),)

def sl_call_8ec1f2bacad6e69f(arg0, arg1, arg2):
    return sl_f_8ec1f2bacad6e69f_v0(arg0, arg1, arg2)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)