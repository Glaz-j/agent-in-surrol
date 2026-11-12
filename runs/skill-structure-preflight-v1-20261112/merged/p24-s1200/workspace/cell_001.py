

def sl_f_70a7c4a4229e5e09_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(arg4, robo.move_to(arg0.tolist(), gripper=arg5, target_yaw=arg1.object_yaw, step_clip=arg6 * arg2, max_steps=arg7))
    print(arg8, robo.set_gripper(True, steps=arg9))
    print(arg10, robo.move_to([arg0[arg11], arg0[arg12], arg3], gripper=-arg13, max_steps=arg14))
    print(robo.state())
    return ()

def sl_call_70a7c4a4229e5e09(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    return sl_f_70a7c4a4229e5e09_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_79858d639d1731a0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    local0 = robo.state()
    print(local0)
    local1 = arg0 * local0.world_scale
    local2 = np.array(local0.grasp_point)
    local3 = np.array(local0.place_point)
    local4 = local2[arg1] + arg2 * local1
    print(arg3)
    print(robo.move_to([local2[arg4], local2[arg5], local2[arg6] + arg7 * local1], gripper=arg8, target_yaw=local0.object_yaw, step_clip=local1, max_steps=arg9))
    return (local0, local1, local2, local3, local4)

def sl_call_79858d639d1731a0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    return sl_f_79858d639d1731a0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_c5e19a829820817e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to([arg1[arg4], arg1[arg5], arg0], gripper=-arg6, step_clip=arg7 * arg2, max_steps=arg8))
    return ()

def sl_call_c5e19a829820817e(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return sl_f_c5e19a829820817e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_c9ed29d398c017a2_v0(arg0, arg1):
    print(arg0, robo.set_gripper(False, steps=arg1))
    return ()

def sl_call_c9ed29d398c017a2(arg0, arg1):
    return sl_f_c9ed29d398c017a2_v0(arg0, arg1)

s, u, g, p, high = sl_call_79858d639d1731a0(0.01, 2, 3.5, 'Plan: hover/turn ~13, descend ~9, close 4, lift ~9, transfer ~8, release 6 = ~49 steps; free travel at full speed saves margin.', 0, 1, 2, 2.5, 1, 15)