after = robo.state()
slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
target = probe.final_deg - math.degrees(after.misorientation) / slope
print(robo.roll_to(target, max_steps=10))