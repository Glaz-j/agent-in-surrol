

def sl_f_2c64f6c1d89b418d_v0(arg0, arg1):
    print(robo.move_to(arg0, -1, arm=1, step_clip=0.5 * arg1, max_steps=12))
    return ()

def sl_call_2c64f6c1d89b418d(arg0, arg1):
    return sl_f_2c64f6c1d89b418d_v0(arg0, arg1)

def sl_f_2ef33ec20d2063b8_v0(arg0, arg1):
    print(robo.move_to(arg0.tolist(), 1, arm=1, target_pitch=-math.pi / 6, step_clip=0.5 * arg1, max_steps=3))
    return ()

def sl_call_2ef33ec20d2063b8(arg0, arg1):
    return sl_f_2ef33ec20d2063b8_v0(arg0, arg1)

def sl_f_4773c98e127bc412_v0(arg0, arg1):
    print(robo.move_to(arg0.tolist(), 1, arm=0, step_clip=0.5 * arg1, max_steps=6))
    return ()

def sl_call_4773c98e127bc412(arg0, arg1):
    return sl_f_4773c98e127bc412_v0(arg0, arg1)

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

def sl_f_b6765379a4d6bc9d_v0(arg0, arg1, arg2):
    print(robo.move_to_both(arg0.tolist(), -1, arg1.tolist(), 1, target_angle0=-math.pi / 6, target_angle1=-math.pi / 6, step_clip=0.5 * arg2, max_steps=15))
    return ()

def sl_call_b6765379a4d6bc9d(arg0, arg1, arg2):
    return sl_f_b6765379a4d6bc9d_v0(arg0, arg1, arg2)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)