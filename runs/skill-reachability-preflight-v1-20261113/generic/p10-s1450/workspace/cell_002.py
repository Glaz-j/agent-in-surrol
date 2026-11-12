hs_context_1 = {'group': {'scope': 'ecm', 'interface_mode': 'sequence', 'methods': ['roll_to'], 'roles': {'roll_to': ['deg', 'tol_deg', 'max_steps']}, 'action_count': 1, 'statement_count': 5, 'has_grip': False, 'has_both': False, 'key': '7a40de89a31364b5036c1d72f79ea5a722b8fa8d3e0a6e1783557f19d9ec73e0'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
after = robo.state()
slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
target = probe.final_deg - math.degrees(probe.misorientation_after) / slope
print('calibrated target (deg):', target)
print(hs_call_roll_to(hs_context_1, arg0=target, arg2=30, arg1=None))