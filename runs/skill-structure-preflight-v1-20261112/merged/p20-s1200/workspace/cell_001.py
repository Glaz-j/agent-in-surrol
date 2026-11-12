

def sl_f_bd93eb6101b14286_v0():
    local0 = robo.state()
    print(local0)
    local1 = robo.track(steps=local0.steps_left)
    print(local1)
    print(robo.state())
    return (local0, local1)

def sl_call_bd93eb6101b14286():
    return sl_f_bd93eb6101b14286_v0()

st, result = sl_call_bd93eb6101b14286()