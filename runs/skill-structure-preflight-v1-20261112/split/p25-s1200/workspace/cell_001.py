

def sl_f_2ef33ec20d2063b8_v0(arg0, arg1):
    print(robo.move_to(arg0.tolist(), 1, arm=1, target_pitch=-math.pi / 6, step_clip=0.5 * arg1, max_steps=3))
    return ()

def sl_call_2ef33ec20d2063b8(arg0, arg1):
    return sl_f_2ef33ec20d2063b8_v0(arg0, arg1)

def sl_f_5ca58fb51d001a95_v0():
    print(robo.set_gripper(True, arm=1, steps=4))
    return ()

def sl_call_5ca58fb51d001a95():
    return sl_f_5ca58fb51d001a95_v0()

def sl_f_725664e23270327a_v0():
    print(robo.set_gripper(False, arm=0, steps=2))
    return ()

def sl_call_725664e23270327a():
    return sl_f_725664e23270327a_v0()

def sl_f_8f42b30facdb345d_v0(arg0, arg1, arg2):
    print(robo.move_to_both(arg0.tolist(), -1, arg1.tolist(), 1, target_angle0=-math.pi / 6, target_angle1=-math.pi / 6, step_clip=0.5 * arg2, max_steps=12))
    return ()

def sl_call_8f42b30facdb345d(arg0, arg1, arg2):
    return sl_f_8f42b30facdb345d_v0(arg0, arg1, arg2)

def sl_f_b3f832c00cb77797_v0(arg0, arg1):
    print(robo.move_to(arg0.tolist(), 1, arm=0, step_clip=0.5 * arg1, max_steps=5))
    return ()

def sl_call_b3f832c00cb77797(arg0, arg1):
    return sl_f_b3f832c00cb77797_v0(arg0, arg1)

def sl_f_f247166806d97d17_v0(arg0, arg1):
    print(robo.move_to(list(arg0), -1, arm=1, step_clip=0.5 * arg1, max_steps=12))
    return ()

def sl_call_f247166806d97d17(arg0, arg1):
    return sl_f_f247166806d97d17_v0(arg0, arg1)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)