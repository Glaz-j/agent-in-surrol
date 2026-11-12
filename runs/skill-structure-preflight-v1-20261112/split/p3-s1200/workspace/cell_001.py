

def sl_f_11d9364b370109d4_v0(arg0):
    print(robo.move_to(arg0.desired_goal, gripper=1.0, step_clip=0.05, max_steps=15))
    return ()

def sl_call_11d9364b370109d4(arg0):
    return sl_f_11d9364b370109d4_v0(arg0)

s = robo.state()
print(s)
sl_call_11d9364b370109d4(s)
print(robo.state())