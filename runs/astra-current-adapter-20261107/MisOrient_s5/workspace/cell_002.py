if not robo.done:
    slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
    target = probe.final_deg - math.degrees(probe.misorientation_after) / slope
    print('Calibrated slope:', slope, 'Target roll (deg):', target)
    result = robo.roll_to(target, max_steps=robo.state().steps_left)
    print(result)
print('Success:', robo.done)