slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
target = probe.final_deg - math.degrees(probe.misorientation_after) / slope
print('calibrated slope:', slope, 'target roll (deg):', target)
print(robo.roll_to(target, max_steps=30))