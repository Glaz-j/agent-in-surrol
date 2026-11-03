st = robo.state()
print("mode:", st.mode, "| roll:", st.roll_deg, "| mis(rad):", st.misorientation,
      "| steps_left:", st.steps_left, "| success_radius:", st.success_radius, "| terminated:", st.terminated)

# Calibration probe: +6 deg roll tells us how roll maps to misorientation
probe = robo.roll_by(6.0, max_steps=10)
after = robo.state()
print("probe reached:", probe.reached, "steps:", probe.steps_used,
      "| roll:", after.roll_deg, "| mis:", after.misorientation, "| terminated:", after.terminated)

if not after.terminated:
    d_mis = math.degrees(after.misorientation - probe.misorientation_before)
    d_roll = after.roll_deg - probe.start_deg
    slope = d_mis / d_roll
    target = after.roll_deg - math.degrees(after.misorientation) / slope
    target = max(-85.0, min(85.0, target))
    print("d_mis(deg):", d_mis, "d_roll:", d_roll, "slope:", slope, "-> target roll:", target)

    res = robo.roll_to(target, max_steps=40)
    s2 = robo.state()
    print("roll_to reached:", res.reached, "steps:", res.steps_used,
          "| final roll:", s2.roll_deg, "| final mis:", s2.misorientation,
          "| goal_dist:", s2.goal_dist, "| success:", s2.success, "| terminated:", s2.terminated)

    # Fallback correction if still off
    if not s2.terminated and abs(s2.misorientation) > s2.success_radius:
        corr = robo.roll_by(math.degrees(s2.misorientation), max_steps=20)
        s3 = robo.state()
        print("correction reached:", corr.reached, "steps:", corr.steps_used,
              "| roll:", s3.roll_deg, "| mis:", s3.misorientation,
              "| success:", s3.success, "| terminated:", s3.terminated)