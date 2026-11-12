

def sl_f_0cf0c94357f273fc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(robo.move_to(arg0, arg2, arm=arg3, step_clip=arg4, max_steps=arg5))
    print(robo.set_gripper(True, arm=arg6, steps=arg7))
    print(robo.move_to([arg0[arg8], arg0[arg9], arg1], -arg10, arm=arg11, step_clip=arg12, max_steps=arg13))
    print(robo.state(arg14))
    return ()

def sl_call_0cf0c94357f273fc(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    return sl_f_0cf0c94357f273fc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_2743300720328ec6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg1[arg2], -arg3, arg0], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    print(robo.state(arg8))
    print(robo.state(arg9))
    return ()

def sl_call_2743300720328ec6(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    return sl_f_2743300720328ec6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_a738ee7374da3f18_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17):
    local0 = np.array(robo.state(arg0).grasp_point)
    print(robo.move_to([local0[arg1], local0[arg2], arg3], arg4, arm=arg5, target_yaw=robo.state(arg6).object_yaw + math.pi, step_clip=arg7, max_steps=arg8))
    print(robo.move_to(local0, arg9, arm=arg10, step_clip=arg11, max_steps=arg12))
    print(robo.set_gripper(True, arm=arg13, steps=arg14))
    print(robo.set_gripper(False, arm=arg15, steps=arg16))
    print(robo.state(arg17))
    return (local0,)

def sl_call_a738ee7374da3f18(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17):
    return sl_f_a738ee7374da3f18_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17)

def sl_f_d5609c76b096c997_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    local0 = arg2
    local1 = np.array(arg0.grasp_point)
    local2 = local1[arg3] + arg4 * local0
    local3 = local1 + np.array([arg5, arg6, arg7])
    local4 = [arg1.grasp_point[arg8], arg9, arg10]
    print(robo.move_to_both(local4, arg11, local3, arg12, target_angle0=arg1.object_yaw + math.pi, target_angle1=arg0.object_yaw, step_clip=arg13, max_steps=arg14))
    return (local0, local1, local2, local3, local4)

def sl_call_d5609c76b096c997(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    return sl_f_d5609c76b096c997_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_d6ee67d98412a27b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16):
    local0 = robo.state(arg0)
    print(robo.move_to([local0.tip_pos[arg1], local0.tip_pos[arg2], arg3], arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    local1 = robo.state(arg8)
    local2 = local1.place_point
    print(robo.move_to([local2[arg9], local2[arg10], local1.tip_pos[arg11]], -arg12, arm=arg13, step_clip=arg14, max_steps=arg15))
    print(robo.state(arg16))
    return (local0, local1, local2)

def sl_call_d6ee67d98412a27b(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16):
    return sl_f_d6ee67d98412a27b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16)

def sl_f_e195707f802d97c8_v0(arg0, arg1, arg2):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    print(robo.state(arg2))
    return ()

def sl_call_e195707f802d97c8(arg0, arg1, arg2):
    return sl_f_e195707f802d97c8_v0(arg0, arg1, arg2)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)