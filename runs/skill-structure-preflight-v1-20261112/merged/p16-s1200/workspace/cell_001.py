

def sl_f_0cf0c94357f273fc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(robo.move_to(arg0, arg2, arm=arg3, step_clip=arg4, max_steps=arg5))
    print(robo.set_gripper(True, arm=arg6, steps=arg7))
    print(robo.move_to([arg0[arg8], arg0[arg9], arg1], -arg10, arm=arg11, step_clip=arg12, max_steps=arg13))
    print(robo.state(arg14))
    return ()

def sl_call_0cf0c94357f273fc(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    return sl_f_0cf0c94357f273fc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_197a3f75af9c48b5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    local0 = robo.state(arg0)
    local1 = np.array(local0.grasp_point)
    print(robo.move_to([local1[arg1], local1[arg2], arg3], arg4, arm=arg5, target_yaw=local0.object_yaw + math.pi, step_clip=arg6, max_steps=arg7))
    print(robo.move_to(local1, arg8, arm=arg9, step_clip=arg10, max_steps=arg11))
    print(robo.set_gripper(True, arm=arg12, steps=arg13))
    print(robo.state(arg14))
    print(robo.state(arg15))
    return (local0, local1)

def sl_call_197a3f75af9c48b5(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    return sl_f_197a3f75af9c48b5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15)

def sl_f_99394acfc97628c5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    local0 = arg0.object_yaw
    print(robo.move_to_both(arg1, arg4, arg2, arg5, target_angle0=arg3, target_angle1=local0, step_clip=arg6, max_steps=arg7))
    print(robo.state(arg8))
    print(robo.state(arg9))
    return (local0,)

def sl_call_99394acfc97628c5(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    return sl_f_99394acfc97628c5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_a0e13103d62a45c0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = robo.state(arg0)
    local1 = np.array(local0.place_point)
    print(robo.move_to([local1[arg1], local1[arg2], local0.tip_pos[arg3]], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    print(robo.state(arg8))
    return (local0, local1)

def sl_call_a0e13103d62a45c0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return sl_f_a0e13103d62a45c0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_cbe49d5ed84f4ad6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    print(robo.move_to([arg2, -arg3, arg4], arg5, arm=arg6, step_clip=arg7, max_steps=arg8))
    print(robo.state(arg9))
    print(robo.state(arg10))
    return ()

def sl_call_cbe49d5ed84f4ad6(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    return sl_f_cbe49d5ed84f4ad6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)

def sl_f_dc04a9a10a1256d0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg2[arg3], arg0, arg1], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    print(robo.state(arg8))
    print(robo.state(arg9))
    return ()

def sl_call_dc04a9a10a1256d0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    return sl_f_dc04a9a10a1256d0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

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