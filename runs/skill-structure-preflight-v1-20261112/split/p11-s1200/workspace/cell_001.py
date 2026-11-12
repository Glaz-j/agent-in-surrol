

def sl_f_e1d86a5ee9df888c_v0(arg0):
    print(robo.track(steps=min(arg0.steps_left, 50), tol_px=0.6))
    return ()

def sl_call_e1d86a5ee9df888c(arg0):
    return sl_f_e1d86a5ee9df888c_v0(arg0)

st = robo.state()
print(st)
sl_call_e1d86a5ee9df888c(st)