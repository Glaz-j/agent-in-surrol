import math

before = robo.state()
if before.mode == 'roll' and not before.terminated and not before.truncated and before.steps_left > 0:
    probe_delta = 6.0 if before.misorientation >= 0.0 else -6.0
    probe = robo.roll_by(probe_delta, max_steps=min(6, before.steps_left))
    print(probe)
    remaining = before.steps_left - probe.steps_used
    if not probe.terminated and not probe.truncated and remaining > 0:
        delta_roll = probe.final_deg - probe.start_deg
        slope = -1.0
        if abs(delta_roll) > 1e-6:
            measured_slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / delta_roll
            if abs(measured_slope) > 1e-6:
                slope = measured_slope
        target = probe.final_deg - math.degrees(probe.misorientation_after) / slope
        result = robo.roll_to(target, max_steps=remaining)
        print(result)
