

def sl_f_d24cf46d88b0b127_v0(arg0):
    print(robo.roll_to(arg0, max_steps=10))
    return ()

def sl_call_d24cf46d88b0b127(arg0):
    return sl_f_d24cf46d88b0b127_v0(arg0)

def sl_f_fc2cef4eb8ffee41_v0():
    local0 = robo.roll_by(6.0, max_steps=5)
    return (local0,)

def sl_call_fc2cef4eb8ffee41():
    return sl_f_fc2cef4eb8ffee41_v0()

before = robo.state()
print(before)
probe, = sl_call_fc2cef4eb8ffee41()
print(probe)