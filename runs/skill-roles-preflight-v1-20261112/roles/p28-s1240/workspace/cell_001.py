

def sl_f_a95f15d7816b8fdd_v0(arg0, arg1, arg2):
    return (robo.track(steps=arg0, tol_px=arg1, target_ndc=arg2),)

def sl_call_a95f15d7816b8fdd(arg0, arg1, arg2):
    return sl_f_a95f15d7816b8fdd_v0(arg0, arg1, arg2)

st = robo.state()
print(st)
if not st.terminated and st.mode == 'track':
    print(sl_call_a95f15d7816b8fdd(arg0=min(50, st.steps_left), arg1=0.6, arg2=None)[0])
print(robo.state())