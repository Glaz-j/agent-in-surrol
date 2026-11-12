

def sl_f_07607c6aab5f30da_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = robo.state()
    print(local0)
    local1 = np.array(local0.grasp_point)
    local2 = np.array(local0.place_point)
    local3 = arg0 * local0.world_scale
    print(arg1)
    print(robo.move_to(local1 + [arg2, arg3, arg4 * local3], gripper=arg5, step_clip=arg6 * local3, max_steps=arg7))
    return (local0, local1, local2, local3)

def sl_call_07607c6aab5f30da(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return sl_f_07607c6aab5f30da_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_a9ab734a871f3811_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    print(arg3, robo.move_to([arg0[arg4], arg0[arg5], arg2[arg6] + arg7 * arg1], gripper=-arg8, step_clip=arg9 * arg1, max_steps=arg10))
    return ()

def sl_call_a9ab734a871f3811(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    return sl_f_a9ab734a871f3811_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)

def sl_f_b9721a7425a92d7b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    print(arg2, robo.move_to(arg0, gripper=arg3, step_clip=arg4 * arg1, max_steps=arg5))
    print(arg6, robo.set_gripper(True, steps=arg7))
    print(arg8, robo.move_to(arg0 + [arg9, arg10, arg11 * arg1], gripper=-arg12, max_steps=arg13))
    print(robo.state())
    return ()

def sl_call_b9721a7425a92d7b(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    return sl_f_b9721a7425a92d7b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)

def sl_f_e76cfe65b7b819eb_v0(arg0, arg1, arg2, arg3, arg4, arg5):
    print(arg2, robo.move_to(arg0, gripper=-arg3, step_clip=arg4 * arg1, max_steps=arg5))
    return ()

def sl_call_e76cfe65b7b819eb(arg0, arg1, arg2, arg3, arg4, arg5):
    return sl_f_e76cfe65b7b819eb_v0(arg0, arg1, arg2, arg3, arg4, arg5)

s, g, goal, u = sl_call_07607c6aab5f30da(0.01, 'Plan: hover ~10, descent ~9, close 4, lift ~9, transport ~8, final ~3; under 50 steps.', 0, 0, 2.5, 1, 0.8, 13)