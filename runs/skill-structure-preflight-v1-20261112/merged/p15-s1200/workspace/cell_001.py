

def sl_f_27b00764cc87b425_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = robo.state(arg1).place_point
    print(arg2, local0)
    print(robo.move_to(local0, -arg3, arm=arg4, step_clip=arg5 * arg0, max_steps=arg6))
    print(robo.state(arg7))
    return (local0,)

def sl_call_27b00764cc87b425(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return sl_f_27b00764cc87b425_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_7c13b93fdaba3497_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    local0 = robo.state(arg0)
    local1 = robo.state(arg1)
    local2 = arg2 * local0.world_scale
    local3 = np.array(local0.grasp_point)
    local4 = np.array(local1.grasp_point)
    print(arg3)
    print(robo.move_to_both(local3.tolist(), -arg4, (local4 + [arg5, arg6, arg7 * local2]).tolist(), arg8, target_angle0=-math.pi / arg9, target_angle1=-math.pi / arg10, step_clip=arg11 * local2, max_steps=arg12))
    print(robo.state(arg13))
    return (local0, local1, local2, local3, local4)

def sl_call_7c13b93fdaba3497(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    return sl_f_7c13b93fdaba3497_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)

def sl_f_b9b6bda103b2dc35_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    local0 = np.array(robo.state(arg2).tip_pos) + [-arg3, arg4, arg5]
    print(robo.move_to(local0.tolist(), arg6, arm=arg7, step_clip=arg8, max_steps=arg9))
    print(robo.state(arg10))
    print(robo.state(arg11))
    return (local0,)

def sl_call_b9b6bda103b2dc35(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    return sl_f_b9b6bda103b2dc35_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)

def sl_f_d1fff77be550100a_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    local0 = np.array(robo.state(arg0).grasp_point)
    print(robo.move_to((local0 + [arg1, arg2, arg3]).tolist(), arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    print(robo.move_to(local0.tolist(), arg8, arm=arg9, step_clip=arg10, max_steps=arg11))
    print(robo.set_gripper(True, arm=arg12, steps=arg13))
    print(robo.state(arg14))
    return (local0,)

def sl_call_d1fff77be550100a(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    return sl_f_d1fff77be550100a_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

print(robo.state(0))
print(robo.state(1))