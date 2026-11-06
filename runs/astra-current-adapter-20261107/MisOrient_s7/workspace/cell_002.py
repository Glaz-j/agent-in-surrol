after = robo.state()
if not after.terminated:
    slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
    target = after.roll_deg - math.degrees(after.misorientation) / slope
    print(robo.roll_to(target, max_steps=min(30, after.steps_left)))
print(robo.state())