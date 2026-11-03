before = robo.state()
probe = robo.roll_by(6.0, max_steps=5)
after = robo.state()
d_mis = math.degrees(after.misorientation - before.misorientation)
d_roll = after.roll_deg - before.roll_deg
slope = d_mis / d_roll
print("probe", probe.final_deg, probe.misorientation_before, probe.misorientation_after,
      "d_mis", d_mis, "d_roll", d_roll, "slope", slope)
target = after.roll_deg - math.degrees(after.misorientation) / slope
print("target roll", target)
res = robo.roll_to(target, max_steps=40)
print(res)
st = robo.state()
print("done", robo.done, "mis_deg", math.degrees(st.misorientation), "goal_dist", st.goal_dist, "steps_left", st.steps_left)