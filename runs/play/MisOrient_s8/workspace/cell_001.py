st = robo.state()
print(st.mode, st.roll_deg, st.misorientation, st.goal_dist, st.success_radius, st.steps_left)

probe = robo.roll_by(6.0, max_steps=10)
s2 = robo.state()
d_mis = math.degrees(s2.misorientation - st.misorientation)
d_roll = s2.roll_deg - st.roll_deg
slope = d_mis / d_roll
target = s2.roll_deg - math.degrees(s2.misorientation) / slope
print("probe:", probe.reached, probe.steps_used, "slope", slope, "target_roll", target)

res = robo.roll_to(target, max_steps=30)
s3 = robo.state()
print(res.reached, res.steps_used, res.terminated, res.truncated)
print("final roll", s3.roll_deg, "mis", s3.misorientation, "dist", s3.goal_dist, "success", s3.success, "done", robo.done)