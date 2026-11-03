b_mis, a_mis = math.degrees(probe.misorientation_before), math.degrees(probe.misorientation_after)
d_roll = after.roll_deg - probe.start_deg
slope = (a_mis - b_mis) / d_roll
target = after.roll_deg - a_mis / slope
print("slope", slope, "target_roll", target)
res = robo.roll_to(target, max_steps=30)
print(res)
print(robo.state())