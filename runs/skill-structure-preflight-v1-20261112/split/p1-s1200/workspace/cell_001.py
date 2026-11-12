

def sl_f_036c26094dbb5433_v0(arg0):
    print(robo.move_to(arg0.tolist(), -1, arm=1, step_clip=0.035, max_steps=8))
    return ()

def sl_call_036c26094dbb5433(arg0):
    return sl_f_036c26094dbb5433_v0(arg0)

def sl_f_0480ee52ab19a4ed_v0():
    print(robo.set_gripper(False, arm=0, steps=6))
    return ()

def sl_call_0480ee52ab19a4ed():
    return sl_f_0480ee52ab19a4ed_v0()

def sl_f_15ad45b58555c1b6_v0(arg0, arg1):
    print(robo.move_to([arg1[0], arg1[1], arg0], -1, arm=1, step_clip=0.025, max_steps=7))
    return ()

def sl_call_15ad45b58555c1b6(arg0, arg1):
    return sl_f_15ad45b58555c1b6_v0(arg0, arg1)

def sl_f_1ac21024273cf0d6_v0():
    print(robo.set_gripper(True, arm=1, steps=3))
    return ()

def sl_call_1ac21024273cf0d6():
    return sl_f_1ac21024273cf0d6_v0()

def sl_f_217e30d0d369f2d3_v0(arg0, arg1, arg2, arg3):
    print(robo.move_to_both(arg2.tolist(), 1, arg3.tolist(), 1, target_angle0=arg0, target_angle1=arg1, step_clip=0.05, max_steps=9))
    return ()

def sl_call_217e30d0d369f2d3(arg0, arg1, arg2, arg3):
    return sl_f_217e30d0d369f2d3_v0(arg0, arg1, arg2, arg3)

def sl_f_385a6badb91d48f6_v0(arg0, arg1):
    print(robo.move_to(arg1.tolist(), 1, arm=1, target_yaw=arg0, step_clip=0.025, max_steps=5))
    return ()

def sl_call_385a6badb91d48f6(arg0, arg1):
    return sl_f_385a6badb91d48f6_v0(arg0, arg1)

def sl_f_51f96b266f6f91b3_v0(arg0):
    print(robo.move_to([arg0[0], arg0[1], 3.725], 1, arm=1, step_clip=0.04, max_steps=2))
    return ()

def sl_call_51f96b266f6f91b3(arg0):
    return sl_f_51f96b266f6f91b3_v0(arg0)

def sl_f_6cb64986c70df97c_v0(arg0):
    print(robo.move_to(arg0.tolist(), 1, arm=0, step_clip=0.02, max_steps=3))
    return ()

def sl_call_6cb64986c70df97c(arg0):
    return sl_f_6cb64986c70df97c_v0(arg0)

def sl_f_6fc07e9bbc059feb_v0():
    print(robo.set_gripper(False, arm=1, steps=2))
    return ()

def sl_call_6fc07e9bbc059feb():
    return sl_f_6fc07e9bbc059feb_v0()

def sl_f_e6b1d60e3362d2f9_v0(arg0, arg1):
    print(robo.move_to([arg0[0], arg0[1], 3.725], 1, arm=0, target_yaw=arg1.object_yaw + math.pi, step_clip=0.05, max_steps=3))
    return ()

def sl_call_e6b1d60e3362d2f9(arg0, arg1):
    return sl_f_e6b1d60e3362d2f9_v0(arg0, arg1)

def sl_f_ea53543a62bcc607_v0(arg0):
    print(robo.move_to([arg0[0], arg0[1], 3.69066], -1, arm=0, step_clip=0.035, max_steps=5))
    return ()

def sl_call_ea53543a62bcc607(arg0):
    return sl_f_ea53543a62bcc607_v0(arg0)

def sl_f_fb15919c790dff76_v0():
    print(robo.set_gripper(True, arm=0, steps=3))
    return ()

def sl_call_fb15919c790dff76():
    return sl_f_fb15919c790dff76_v0()

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)