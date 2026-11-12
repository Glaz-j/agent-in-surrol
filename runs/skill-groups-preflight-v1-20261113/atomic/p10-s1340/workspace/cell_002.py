after = robo.state()
slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
target = probe.final_deg - math.degrees(probe.misorientation_after) / slope
print('calibrated target (deg):', target)
hs_context_1 = {'group': {'scope': 'ecm', 'interface_mode': 'sequence', 'methods': ['roll_to'], 'roles': {'roll_to': ['deg', 'tol_deg', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '1a2399fc3e13ee9c6f2ad21398a8bfb6003e2eb96db05dc65b0f9b1a12d81db1'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_roll_to(hs_context_1, arg0=target, arg2=30, arg1=None))