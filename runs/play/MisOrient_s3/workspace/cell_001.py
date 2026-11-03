import math

st = robo.state()
print("mode:", st.mode, "roll:", st.roll_deg, "mis_deg:", math.degrees(st.misorientation), "steps_left:", st.steps_left)

assert st.mode == "roll"

# Calibration probe: learn how roll maps to misorientation
probe = robo.roll_by(6.0)
after = robo.state()
d_mis = math.degrees(after.misorientation - probe.misorientation_before)
d_roll = after.roll_deg - probe.start_deg
slope = d_mis / d_roll
target = after.roll_deg - math.degrees(after.misorientation) / slope
print("probe: d_mis=%.3f deg, d_roll=%.3f deg, slope=%.4f, target_roll=%.3f deg" % (d_mis, d_roll, slope, target))

try:
    res = robo.roll_to(target, max_steps=30)
    print("roll_to:", res)
except BaseException as e:
    print("roll_to raised:", type(e).__name__, e)

fin = robo.state()
print("FINAL roll=%.3f mis_deg=%.4f success=%s terminated=%s truncated=%s steps=%d" % (
    fin.roll_deg, math.degrees(fin.misorientation) if fin.misorientation is not None else float('nan'),
    fin.success, fin.terminated, fin.truncated, fin.step))