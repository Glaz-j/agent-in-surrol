slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
target = probe.final_deg - math.degrees(probe.misorientation_after) / slope
print('slope:', slope, 'target roll degrees:', target)
print(robo.roll_to(target, max_steps=30))
print(robo.state())