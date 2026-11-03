st = robo.state()
print(st.mode, st.roll_deg, st.misorientation, st.goal_dist, st.steps_left)
before = st
probe = robo.roll_by(6.0)
after = robo.state()
print(probe)
print("after", after.roll_deg, after.misorientation, after.terminated, after.steps_left)
d_mis = math.degrees(after.misorientation - before.misorientation)
d_roll = after.roll_deg - before.roll_deg
slope = d_mis / d_roll
target = after.roll_deg - math.degrees(after.misorientation) / slope
print("d_mis", d_mis, "d_roll", d_roll, "slope", slope, "target", target)