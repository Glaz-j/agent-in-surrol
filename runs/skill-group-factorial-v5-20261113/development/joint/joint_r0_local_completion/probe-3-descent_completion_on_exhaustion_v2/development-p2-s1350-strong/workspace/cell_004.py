hs_context_2 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 2, 'has_grip': False, 'has_both': False, 'key': 'bc04befbbb477f1bedc6a951999f80258c2aa450e5c95760e2674275ff95a64b'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_2, arg0=handoff1.tolist(), arg1=-1, arg2=1, arg6=0.035, arg7=8, arg3=None, arg4=None, arg5=None))
print(robo.state(0))
print(robo.state(1))