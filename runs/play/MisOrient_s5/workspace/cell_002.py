before = robo.state()
probe = robo.roll_by(6.0, max_steps=10)
after = robo.state()
print("probe:", probe.start_deg, probe.final_deg, probe.misorientation_before, probe.misorientation_after, probe.reached, probe.terminated)

d_mis = math.degrees(after.misorientation - before.misorientation)
d_roll = after.roll_deg - before.roll_deg
slope = d_mis / d_roll
target = after.roll_deg - math.degrees(after.misorientation) / slope
print("d_mis=%.4f d_roll=%.4f slope=%.4f target=%.4f" % (d_mis, d_roll, slope, target))