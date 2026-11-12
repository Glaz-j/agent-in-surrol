

def sl_f_b27c0c4f95ccb245_v0(arg0):
    local0 = robo.track(steps=arg0.steps_left)
    return (local0,)

def sl_call_b27c0c4f95ccb245(arg0):
    return sl_f_b27c0c4f95ccb245_v0(arg0)

st = robo.state()
print(st)
result, = sl_call_b27c0c4f95ccb245(st)
print(result)
print(robo.state())