st = robo.state()
if st.mode == 'roll' and not st.terminated and not st.truncated and st.steps_left > 0:
    probe = robo.roll_by(6.0, max_steps=min(6, st.steps_left))
    print(probe)
    remaining = st.steps_left - probe.steps_used
    if not probe.terminated and not probe.truncated and remaining > 0:
        delta_roll = probe.final_deg - probe.start_deg
        delta_error = probe.misorientation_after - probe.misorientation_before
        if abs(delta_roll) > 1e-6 and abs(delta_error) > 1e-9:
            target = probe.final_deg - probe.misorientation_after * delta_roll / delta_error
        else:
            target = probe.final_deg + probe.misorientation_after * 180.0 / 3.141592653589793
        target = max(-85.0, min(85.0, target))
        result = robo.roll_to(target, max_steps=remaining)
        print(result)
