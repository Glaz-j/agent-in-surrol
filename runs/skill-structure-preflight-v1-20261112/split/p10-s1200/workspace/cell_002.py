after = robo.state()
slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
target = probe.final_deg - math.degrees(probe.misorientation_after) / slope
print('calibrated target (deg):', target)
sl_call_b1f171c1d3e5b859(target)