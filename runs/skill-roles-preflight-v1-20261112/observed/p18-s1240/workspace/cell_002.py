after = robo.state()
slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
target = after.roll_deg - math.degrees(after.misorientation) / slope
print('slope:', slope, 'target_deg:', target)
print(sl_call_488b0794c9f8ad37(arg0=target, arg2=30, arg1=None)[0])