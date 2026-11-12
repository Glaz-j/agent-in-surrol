

def sl_f_baf22e0adecce552_v0(arg0):
    print(robo.move_to(arg0.desired_goal, gripper=1.0, step_clip=0.05, max_steps=20))
    return ()

def sl_call_baf22e0adecce552(arg0):
    return sl_f_baf22e0adecce552_v0(arg0)

s = robo.state()
print(s)
sl_call_baf22e0adecce552(s)