

def sl_f_06f97f2bf754a498_v0(arg0, arg1):
    local0 = robo.state()
    print(local0)
    print(robo.track(steps=min(local0.steps_left, arg0), tol_px=arg1))
    return (local0,)

def sl_call_06f97f2bf754a498(arg0, arg1):
    return sl_f_06f97f2bf754a498_v0(arg0, arg1)

st, = sl_call_06f97f2bf754a498(50, 0.6)