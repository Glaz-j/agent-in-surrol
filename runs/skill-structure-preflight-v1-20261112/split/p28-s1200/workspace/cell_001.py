

def sl_f_20b9c2ab89df8f16_v0(arg0):
    print(robo.track(steps=min(50, arg0.steps_left), tol_px=0.6))
    return ()

def sl_call_20b9c2ab89df8f16(arg0):
    return sl_f_20b9c2ab89df8f16_v0(arg0)

st = robo.state()
print(st)
if not st.terminated and st.mode == 'track':
    sl_call_20b9c2ab89df8f16(st)
print(robo.state())