

def sl_f_392120a4cf545f11_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to([arg1[arg4], arg1[arg5], arg0], gripper=-arg6, step_clip=arg7 * arg2, max_steps=arg8))
    print(robo.state())
    return ()

def sl_call_392120a4cf545f11(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return sl_f_392120a4cf545f11_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_66193031c030f511_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    print(arg3, robo.move_to(arg0.tolist(), gripper=arg4, target_yaw=arg1.object_yaw, step_clip=arg5 * arg2, max_steps=arg6))
    print(arg7, robo.set_gripper(True, steps=arg8))
    local0 = arg0[arg9] + arg10 * arg2
    print(arg11, robo.move_to([arg0[arg12], arg0[arg13], local0], gripper=-arg14, max_steps=arg15))
    print(robo.state())
    return (local0,)

def sl_call_66193031c030f511(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    return sl_f_66193031c030f511_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15)

def sl_f_db10c23c079bd9a1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = robo.state()
    print(local0)
    local1 = np.array(local0.grasp_point)
    local2 = arg0 * local0.world_scale
    local3 = np.array(local0.place_point)
    print(arg1)
    print(robo.move_to([local1[arg2], local1[arg3], local1[arg4] + arg5 * local2], gripper=arg6, target_yaw=local0.object_yaw, step_clip=arg7 * local2, max_steps=arg8))
    return (local0, local1, local2, local3)

def sl_call_db10c23c079bd9a1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return sl_f_db10c23c079bd9a1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

s, g, u, goal = sl_call_db10c23c079bd9a1(0.01, 'Plan: hover/align ~7 steps, descent ~9, close 4, lift ~9, carry ~4; under 50.', 0, 1, 2, 2.5, 1, 0.8, 12)