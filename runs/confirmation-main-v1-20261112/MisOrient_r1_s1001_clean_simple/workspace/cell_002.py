after = robo.state()
slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
target = after.roll_deg - math.degrees(after.misorientation) / slope
print('slope:', slope, 'target_deg:', target)
print(robo.roll_to(target, max_steps=30))