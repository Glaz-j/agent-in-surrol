st = robo.state()
print("mode:", st.mode, "roll:", st.roll_deg, "mis(deg):", math.degrees(st.misorientation), "steps_left:", st.steps_left)
probe = robo.roll_by(6.0, max_steps=10)
print("probe:", probe.reached, probe.start_deg, "->", probe.final_deg, "mis_before:", probe.misorientation_before, "mis_after:", probe.misorientation_after, "steps:", probe.steps_used, "term:", probe.terminated)
st2 = robo.state()
print("after probe roll:", st2.roll_deg, "mis(deg):", math.degrees(st2.misorientation), "steps_left:", st2.steps_left)
d_mis = math.degrees(st2.misorientation - st.misorientation)
d_roll = st2.roll_deg - st.roll_deg
slope = d_mis / d_roll
target = st2.roll_deg - math.degrees(st2.misorientation) / slope
print("slope:", slope, "target roll:", target)
if not st2.terminated:
    res = robo.roll_to(target, max_steps=40)
    print("roll_to:", res.reached, res.final_deg, "err_deg:", res.error_deg, "steps:", res.steps_used, "term:", res.terminated, "trunc:", res.truncated)
    st3 = robo.state()
    print("final goal_dist:", st3.goal_dist, "success:", st3.success, "done:", robo.done, "mis(deg):", math.degrees(st3.misorientation))