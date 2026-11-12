

def sl_f_4d091692d037019e_v0(arg0, arg1):
    local0 = robo.state()
    print(local0)
    print(robo.track(steps=min(arg0, local0.steps_left), tol_px=arg1))
    return (local0,)

def sl_call_4d091692d037019e(arg0, arg1):
    return sl_f_4d091692d037019e_v0(arg0, arg1)

st, = sl_call_4d091692d037019e(50, 0.6)