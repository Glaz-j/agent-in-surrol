

def sl_f_077724897b654cea_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg1[arg3], arg1[arg4], arg1[arg5] + arg6 * arg2], gripper=arg7, target_yaw=arg0, step_clip=arg8 * arg2, max_steps=arg9))
    return ()

def sl_call_077724897b654cea(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    return sl_f_077724897b654cea_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_1d8f0267cb0cb204_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    local0 = robo.state().place_point
    print(robo.move_to([local0[arg2], local0[arg3], arg0], gripper=-arg4, step_clip=arg5 * arg1, max_steps=arg6))
    return (local0,)

def sl_call_1d8f0267cb0cb204(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    return sl_f_1d8f0267cb0cb204_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6)

def sl_f_9e49751a85f4bfa0_v0(arg0):
    print(robo.set_gripper(False, steps=arg0))
    return ()

def sl_call_9e49751a85f4bfa0(arg0):
    return sl_f_9e49751a85f4bfa0_v0(arg0)

def sl_f_ab4efa6d1f4971c1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(robo.move_to(arg1.tolist(), gripper=arg4, target_yaw=arg0, step_clip=arg5 * arg2, max_steps=arg6))
    print(robo.set_gripper(True, steps=arg7))
    print(robo.move_to([arg1[arg8], arg1[arg9], arg3], gripper=-arg10, max_steps=arg11))
    print(robo.state())
    return ()

def sl_call_ab4efa6d1f4971c1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    return sl_f_ab4efa6d1f4971c1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('Plan: hover and align ~10 steps; descend ~9; close 4; lift ~9; transport ~6; release 6. high=', high)
sl_call_077724897b654cea(yaw, g, u, 0, 1, 2, 2.5, 1, 0.8, 13)