st0 = robo.state()
print("mode:", st0.mode, "roll:", st0.roll_deg, "mis(rad):", st0.misorientation, "steps_left:", st0.steps_left)

probe = robo.roll_by(6.0, max_steps=8)
print("probe:", probe)

if probe.terminated:
    print("terminated by probe?", robo.state())
else:
    d_mis = math.degrees(probe.misorientation_after - probe.misorientation_before)
    d_roll = probe.final_deg - probe.start_deg
    slope = d_mis / d_roll
    target = probe.final_deg - math.degrees(probe.misorientation_after) / slope
    print("d_mis(deg)=%.4f d_roll(deg)=%.4f slope=%.5f target_roll=%.4f" % (d_mis, d_roll, slope, target))
    res = robo.roll_to(target, max_steps=45)
    print("roll_to:", res)
    print("final state:", robo.state())