import math

st = robo.state()
if st.mode == 'roll' and not st.terminated and not st.truncated and st.steps_left > 0:
    probe_deg = max(-6.0, min(6.0, math.degrees(st.misorientation)))
    probe = robo.roll_by(probe_deg, max_steps=min(6, st.steps_left))
    remaining = st.steps_left - probe.steps_used
    if not probe.terminated and not probe.truncated and remaining > 0:
        delta_roll = probe.final_deg - probe.start_deg
        delta_error = probe.misorientation_after - probe.misorientation_before
        if abs(delta_roll) > 1e-8 and abs(delta_error) > 1e-10:
            slope = delta_error / delta_roll
            target = probe.final_deg - probe.misorientation_after / slope
        else:
            target = probe.final_deg + math.degrees(probe.misorientation_after)
        result = robo.roll_to(target, max_steps=remaining)