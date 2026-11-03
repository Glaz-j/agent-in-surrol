st = robo.state()
print("mode:", st.mode, "| roll:", st.roll_deg, "| mis(deg):", math.degrees(st.misorientation), "| goal_dist:", st.goal_dist, "| steps_left:", st.steps_left)

before_mis = st.misorientation
before_roll = st.roll_deg

if not st.terminated:
    probe = robo.roll_by(6.0, max_steps=10)
    print("probe: reached", probe.reached, "terminated", probe.terminated,
          "| mis_before", probe.misorientation_before, "mis_after", probe.misorientation_after,
          "| roll", probe.start_deg, "->", probe.final_deg)

    after = robo.state()
    d_mis = math.degrees(after.misorientation - before_mis)
    d_roll = after.roll_deg - before_roll
    slope = d_mis / d_roll
    print("slope:", slope)

    if not after.terminated:
        target = after.roll_deg - math.degrees(after.misorientation) / slope
        print("target roll:", target)
        res = robo.roll_to(target, max_steps=30)
        print("roll_to: reached", res.reached, "terminated", res.terminated,
              "final_deg", res.final_deg, "error_deg", res.error_deg,
              "mis_after_rad", res.misorientation_after)

s = robo.state()
print("FINAL: terminated", s.terminated, "success", s.success, "| mis(deg)", math.degrees(s.misorientation) if s.misorientation is not None else None, "| goal_dist", s.goal_dist, "| steps_left", s.steps_left)
s