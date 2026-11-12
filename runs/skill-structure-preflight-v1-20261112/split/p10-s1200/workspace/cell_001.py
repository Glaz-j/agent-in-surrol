

def sl_f_22ad25a2c51e48cf_v0():
    local0 = robo.roll_by(6.0, max_steps=6)
    return (local0,)

def sl_call_22ad25a2c51e48cf():
    return sl_f_22ad25a2c51e48cf_v0()

def sl_f_b1f171c1d3e5b859_v0(arg0):
    print(robo.roll_to(arg0, max_steps=30))
    return ()

def sl_call_b1f171c1d3e5b859(arg0):
    return sl_f_b1f171c1d3e5b859_v0(arg0)

before = robo.state()
print(before)
probe, = sl_call_22ad25a2c51e48cf()
print(probe)