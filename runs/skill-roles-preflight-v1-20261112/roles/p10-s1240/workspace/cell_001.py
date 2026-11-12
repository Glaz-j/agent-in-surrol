

def sl_f_488b0794c9f8ad37_v0(arg0, arg1, arg2):
    return (robo.roll_to(deg=arg0, tol_deg=arg1, max_steps=arg2),)

def sl_call_488b0794c9f8ad37(arg0, arg1, arg2):
    return sl_f_488b0794c9f8ad37_v0(arg0, arg1, arg2)

def sl_f_87b9a3d940d4848b_v0(arg0, arg1, arg2):
    return (robo.roll_by(deg=arg0, tol_deg=arg1, max_steps=arg2),)

def sl_call_87b9a3d940d4848b(arg0, arg1, arg2):
    return sl_f_87b9a3d940d4848b_v0(arg0, arg1, arg2)

before = robo.state()
print(before)
probe = sl_call_87b9a3d940d4848b(arg0=6.0, arg2=6, arg1=None)[0]
print(probe)