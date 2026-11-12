

def sl_f_03996fca5fca7a17_v0(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), gripper=-arg2, step_clip=arg3 * arg1, max_steps=arg4))
    print(robo.state())
    return ()

def sl_call_03996fca5fca7a17(arg0, arg1, arg2, arg3, arg4):
    return sl_f_03996fca5fca7a17_v0(arg0, arg1, arg2, arg3, arg4)

def sl_f_389e629ba7fd7cde_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    print(robo.move_to(arg0.tolist(), gripper=arg3, target_yaw=arg1.object_yaw, step_clip=arg4 * arg2, max_steps=arg5))
    print(robo.set_gripper(True, steps=arg6))
    print(robo.move_to([arg0[arg7], arg0[arg8], arg0[arg9] + arg10 * arg2], gripper=-arg11, max_steps=arg12))
    print(robo.state())
    return ()

def sl_call_389e629ba7fd7cde(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    return sl_f_389e629ba7fd7cde_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12)

def sl_f_c612193a61a42d75_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = robo.state()
    print(local0)
    local1 = arg0 * local0.world_scale
    local2 = np.array(local0.grasp_point)
    local3 = np.array(local0.desired_goal)
    print(arg1)
    print(robo.move_to([local2[arg2], local2[arg3], local2[arg4] + arg5 * local1], gripper=arg6, target_yaw=local0.object_yaw, step_clip=arg7 * local1, max_steps=arg8))
    return (local0, local1, local2, local3)

def sl_call_c612193a61a42d75(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return sl_f_c612193a61a42d75_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

s, u, g, goal = sl_call_c612193a61a42d75(0.01, 'Plan: hover and align ~8 steps, descend ~9, close 4, lift ~9, goal ~3; total ~33.', 0, 1, 2, 2.5, 1, 0.8, 12)