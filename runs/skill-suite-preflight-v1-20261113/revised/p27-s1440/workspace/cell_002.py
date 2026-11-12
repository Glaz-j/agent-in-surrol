hs_context_1 = {'group': {'scope': 'ecm', 'interface_mode': 'sequence', 'methods': ['roll_to'], 'roles': {'roll_to': ['deg', 'tol_deg', 'max_steps']}, 'action_count': 1, 'statement_count': 4, 'has_grip': False, 'has_both': False, 'key': 'b21bdb8f256be2a36ee547e59c182d83ad4bba03687aeb90dceb258ddcbdb8a4'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
after = robo.state()
slope = math.degrees(probe.misorientation_after - probe.misorientation_before) / (probe.final_deg - probe.start_deg)
target = probe.final_deg - math.degrees(after.misorientation) / slope
print(hs_call_roll_to(hs_context_1, arg0=target, arg2=10, arg1=None))