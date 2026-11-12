

def sl_f_5f6a4298869b0b23_v0(arg0, arg1, arg2):
    local0 = robo.state()
    local1 = math.degrees(arg0.misorientation_after - arg0.misorientation_before) / (arg0.final_deg - arg0.start_deg)
    local2 = arg0.final_deg - math.degrees(arg0.misorientation_after) / local1
    print(arg1, local2)
    print(robo.roll_to(local2, max_steps=arg2))
    return (local0, local1, local2)

def sl_call_5f6a4298869b0b23(arg0, arg1, arg2):
    return sl_f_5f6a4298869b0b23_v0(arg0, arg1, arg2)

def sl_f_a7469e5c6c0ca930_v0(arg0, arg1):
    local0 = robo.state()
    print(local0)
    local1 = robo.roll_by(arg0, max_steps=arg1)
    print(local1)
    return (local0, local1)

def sl_call_a7469e5c6c0ca930(arg0, arg1):
    return sl_f_a7469e5c6c0ca930_v0(arg0, arg1)

before, probe = sl_call_a7469e5c6c0ca930(6.0, 6)