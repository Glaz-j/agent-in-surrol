

def sl_f_0588e95448af6502_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    print(robo.move_to(arg1.tolist(), arg3, arm=arg4, target_yaw=arg0, step_clip=arg5, max_steps=arg6))
    print(robo.set_gripper(True, arm=arg7, steps=arg8))
    print(robo.move_to([arg1[arg9], arg1[arg10], arg2], -arg11, arm=arg12, step_clip=arg13, max_steps=arg14))
    print(robo.state(arg15))
    return ()

def sl_call_0588e95448af6502(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    return sl_f_0588e95448af6502_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15)

def sl_f_10fcc4eeb4705a16_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17):
    local0 = robo.state(arg0)
    local1 = np.array(local0.grasp_point)
    print(robo.move_to([local1[arg1], local1[arg2], arg3], arg4, arm=arg5, target_yaw=local0.object_yaw + math.pi, step_clip=arg6, max_steps=arg7))
    print(robo.move_to(local1.tolist(), arg8, arm=arg9, step_clip=arg10, max_steps=arg11))
    print(robo.set_gripper(True, arm=arg12, steps=arg13))
    print(robo.set_gripper(False, arm=arg14, steps=arg15))
    print(robo.state(arg16))
    print(robo.state(arg17))
    return (local0, local1)

def sl_call_10fcc4eeb4705a16(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17):
    return sl_f_10fcc4eeb4705a16_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17)

def sl_f_578045f20b4e26fd_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    local0 = arg0.object_yaw + math.pi
    local1 = arg1.object_yaw
    print(arg5, arg2, arg3, arg4)
    print(robo.move_to_both(arg2.tolist(), arg6, arg3.tolist(), arg7, target_angle0=local0, target_angle1=local1, step_clip=arg8, max_steps=arg9))
    print(robo.state(arg10))
    return (local0, local1)

def sl_call_578045f20b4e26fd(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    return sl_f_578045f20b4e26fd_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)

def sl_f_6be11349bd833b48_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17, arg18, arg19):
    local0 = robo.state(arg0).tip_pos
    print(robo.move_to([local0[arg1], local0[arg2], arg3], arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    local1 = robo.state(arg8).place_point
    print(robo.move_to([local1[arg9], local1[arg10], arg11], -arg12, arm=arg13, step_clip=arg14, max_steps=arg15))
    print(robo.state(arg16))
    print(robo.set_gripper(False, arm=arg17, steps=arg18))
    print(robo.state(arg19))
    return (local0, local1)

def sl_call_6be11349bd833b48(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17, arg18, arg19):
    return sl_f_6be11349bd833b48_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17, arg18, arg19)

def sl_f_970d6a91dd3bbdf1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    print(robo.move_to(arg0.tolist(), -arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    print(robo.state(arg5))
    print(robo.state(arg6))
    return ()

def sl_call_970d6a91dd3bbdf1(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    return sl_f_970d6a91dd3bbdf1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)