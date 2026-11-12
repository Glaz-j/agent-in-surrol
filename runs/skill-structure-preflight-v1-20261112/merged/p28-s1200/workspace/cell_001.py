

def sl_f_0f5ec43746f2d8b1_v0(arg0, arg1, arg2):
    print(robo.track(steps=min(arg1, arg0.steps_left), tol_px=arg2))
    return ()

def sl_call_0f5ec43746f2d8b1(arg0, arg1, arg2):
    return sl_f_0f5ec43746f2d8b1_v0(arg0, arg1, arg2)

st = robo.state()
print(st)
if not st.terminated and st.mode == 'track':
    sl_call_0f5ec43746f2d8b1(st, 50, 0.6)
print(robo.state())