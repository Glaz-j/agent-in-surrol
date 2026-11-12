

def sl_f_1620f037487d07f0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    local0 = robo.state(arg1).place_point
    print(robo.move_to(local0, -arg2, arm=arg3, step_clip=arg4 * arg0, max_steps=arg5))
    print(robo.state(arg6))
    return (local0,)

def sl_call_1620f037487d07f0(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    return sl_f_1620f037487d07f0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6)

def sl_f_20492d00eb833fa3_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16):
    local0 = np.array(robo.state(arg1).grasp_point)
    local1 = local0.copy()
    local1[arg2] += arg3 * arg0
    print(robo.move_to(local1.tolist(), arg4, arm=arg5, target_pitch=-math.pi / arg6, step_clip=arg7 * arg0, max_steps=arg8))
    print(robo.move_to(local0.tolist(), arg9, arm=arg10, target_pitch=-math.pi / arg11, step_clip=arg12 * arg0, max_steps=arg13))
    print(robo.set_gripper(True, arm=arg14, steps=arg15))
    print(robo.state(arg16))
    return (local0, local1)

def sl_call_20492d00eb833fa3(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16):
    return sl_f_20492d00eb833fa3_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16)

def sl_f_6ab587c45b3ad905_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(robo.set_gripper(False, arm=arg1, steps=arg2))
    local0 = np.array(robo.state(arg3).tip_pos)
    local0[arg4] -= arg5
    print(robo.move_to(local0.tolist(), arg6, arm=arg7, step_clip=arg8 * arg0, max_steps=arg9))
    print(robo.state(arg10))
    print(robo.state(arg11))
    return (local0,)

def sl_call_6ab587c45b3ad905(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    return sl_f_6ab587c45b3ad905_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)

def sl_f_ff07e40594a6376c_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    local0 = arg2 * arg0.world_scale
    local1 = np.array(arg0.grasp_point)
    local2 = np.array(arg1.grasp_point)
    local2[arg3] += arg4 * local0
    print(arg5, local1, local2)
    print(robo.move_to_both(local1.tolist(), -arg6, local2.tolist(), arg7, target_angle0=-math.pi / arg8, target_angle1=-math.pi / arg9, step_clip=arg10 * local0, max_steps=arg11))
    print(robo.state(arg12))
    print(robo.state(arg13))
    return (local0, local1, local2)

def sl_call_ff07e40594a6376c(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    return sl_f_ff07e40594a6376c_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)