

def sl_f_3c2ccfb9fee7ee6f_v0(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), gripper=arg2, step_clip=arg3 * arg1, max_steps=arg4))
    print(robo.state())
    return ()

def sl_call_3c2ccfb9fee7ee6f(arg0, arg1, arg2, arg3, arg4):
    return sl_f_3c2ccfb9fee7ee6f_v0(arg0, arg1, arg2, arg3, arg4)

def sl_f_9e15cc43a78335f4_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = robo.state()
    print(local0)
    local1 = np.array(local0.desired_goal)
    local2 = arg0 * local0.world_scale
    print(robo.move_to([local1[arg1], local1[arg2], local1[arg3] + arg4 * local2], gripper=arg5, step_clip=arg6 * local2, max_steps=arg7))
    return (local0, local1, local2)

def sl_call_9e15cc43a78335f4(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return sl_f_9e15cc43a78335f4_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

s, g, u = sl_call_9e15cc43a78335f4(0.01, 0, 1, 2, 1, 1, 1, 15)