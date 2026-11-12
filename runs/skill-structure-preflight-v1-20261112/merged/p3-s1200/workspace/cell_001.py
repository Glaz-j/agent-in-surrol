

def sl_f_19cccb60fc4ecd32_v0(arg0, arg1, arg2):
    local0 = robo.state()
    print(local0)
    print(robo.move_to(local0.desired_goal, gripper=arg0, step_clip=arg1, max_steps=arg2))
    print(robo.state())
    return (local0,)

def sl_call_19cccb60fc4ecd32(arg0, arg1, arg2):
    return sl_f_19cccb60fc4ecd32_v0(arg0, arg1, arg2)

s, = sl_call_19cccb60fc4ecd32(1.0, 0.05, 15)