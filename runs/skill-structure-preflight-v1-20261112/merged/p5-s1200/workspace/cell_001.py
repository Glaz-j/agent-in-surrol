

def sl_f_6d481d077b534977_v0(arg0, arg1, arg2, arg3, arg4, arg5):
    print(arg2, robo.move_to(arg0.tolist(), gripper=-arg3, step_clip=arg4 * arg1, max_steps=arg5))
    return ()

def sl_call_6d481d077b534977(arg0, arg1, arg2, arg3, arg4, arg5):
    return sl_f_6d481d077b534977_v0(arg0, arg1, arg2, arg3, arg4, arg5)

def sl_f_7c8a9459d5ae52ca_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    print(arg3, robo.move_to(arg0.tolist(), gripper=arg4, step_clip=arg5 * arg1, max_steps=arg6))
    print(arg7, robo.set_gripper(True, steps=arg8))
    print(arg9, robo.move_to([arg0[arg10], arg0[arg11], arg2], gripper=-arg12, max_steps=arg13))
    print(robo.state())
    return ()

def sl_call_7c8a9459d5ae52ca(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    return sl_f_7c8a9459d5ae52ca_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)

def sl_f_c3c76856911558b0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    local0 = robo.state()
    print(local0)
    local1 = arg0 * local0.world_scale
    local2 = np.array(local0.grasp_point)
    local3 = np.array(local0.place_point)
    local4 = local2[arg1] + arg2 * local1
    print(arg3)
    print(robo.move_to([local2[arg4], local2[arg5], local2[arg6] + arg7 * local1], gripper=arg8, step_clip=arg9 * local1, max_steps=arg10))
    return (local0, local1, local2, local3, local4)

def sl_call_c3c76856911558b0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    return sl_f_c3c76856911558b0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)

def sl_f_c5e19a829820817e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to([arg1[arg4], arg1[arg5], arg0], gripper=-arg6, step_clip=arg7 * arg2, max_steps=arg8))
    return ()

def sl_call_c5e19a829820817e(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return sl_f_c5e19a829820817e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

s, u, g, dest, high = sl_call_c3c76856911558b0(0.01, 2, 3.5, 'Plan: hover ~9 steps, descend ~9, close 4, lift ~9, transfer ~6, goal ~3; under 50.', 0, 1, 2, 2.5, 1, 0.8, 12)