

def sl_f_1e93303ec3df663b_v0(arg0, arg1):
    print(arg0, robo.set_gripper(False, steps=arg1))
    print(robo.state())
    return ()

def sl_call_1e93303ec3df663b(arg0, arg1):
    return sl_f_1e93303ec3df663b_v0(arg0, arg1)

def sl_f_5b4071b95b9e0dc1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(arg2, robo.move_to([arg1[arg3], arg1[arg4], arg0], -arg5, step_clip=arg6, max_steps=arg7))
    print(robo.state())
    return ()

def sl_call_5b4071b95b9e0dc1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return sl_f_5b4071b95b9e0dc1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_d21fe888de082e52_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(arg4, robo.move_to(arg1.tolist(), arg5, target_yaw=arg0, step_clip=arg6 * arg2, max_steps=arg7))
    print(arg8, robo.set_gripper(True, steps=arg9))
    print(arg10, robo.move_to([arg1[arg11], arg1[arg12], arg3], -arg13, max_steps=arg14))
    print(robo.state())
    return ()

def sl_call_d21fe888de082e52(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    return sl_f_d21fe888de082e52_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_db13f81d0de8b227_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg1[arg3], arg1[arg4], arg1[arg5] + arg6 * arg2], arg7, target_yaw=arg0, step_clip=arg8 * arg2, max_steps=arg9))
    return ()

def sl_call_db13f81d0de8b227(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    return sl_f_db13f81d0de8b227_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
place = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('plan hover/descent/close/lift/transport/drop; estimated 45 steps', 'high', high)
sl_call_db13f81d0de8b227(yaw, g, u, 0, 1, 2, 2.5, 1, 0.8, 16)