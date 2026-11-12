

def sl_f_2024807ea3469d43_v0(arg0):
    print(robo.move_to(arg0.tolist(), 1, arm=0, step_clip=0.025, max_steps=4))
    return ()

def sl_call_2024807ea3469d43(arg0):
    return sl_f_2024807ea3469d43_v0(arg0)

def sl_f_2c64f6c1d89b418d_v0(arg0, arg1):
    print(robo.move_to(arg0, -1, arm=1, step_clip=0.5 * arg1, max_steps=12))
    return ()

def sl_call_2c64f6c1d89b418d(arg0, arg1):
    return sl_f_2c64f6c1d89b418d_v0(arg0, arg1)

def sl_f_3292cc3d1507cf23_v0(arg0, arg1, arg2):
    print(robo.move_to_both(arg0.tolist(), -1, (arg2 + [0, 0, 0.16 * arg1]).tolist(), 1, target_angle0=-math.pi / 6, target_angle1=-math.pi / 6, step_clip=0.5 * arg1, max_steps=14))
    return ()

def sl_call_3292cc3d1507cf23(arg0, arg1, arg2):
    return sl_f_3292cc3d1507cf23_v0(arg0, arg1, arg2)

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

def sl_f_89bcb04d362052cf_v0(arg0):
    print(robo.move_to(arg0.tolist(), 1, arm=1, step_clip=0.015, max_steps=3))
    return ()

def sl_call_89bcb04d362052cf(arg0):
    return sl_f_89bcb04d362052cf_v0(arg0)

def sl_f_a1a58ea55033a1ed_v0(arg0):
    print(robo.move_to((arg0 + [0, 0, 0.008]).tolist(), 1, arm=1, step_clip=0.025, max_steps=3))
    return ()

def sl_call_a1a58ea55033a1ed(arg0):
    return sl_f_a1a58ea55033a1ed_v0(arg0)

print(robo.state(0))
print(robo.state(1))