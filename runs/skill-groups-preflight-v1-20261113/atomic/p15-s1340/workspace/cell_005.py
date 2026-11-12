target = robo.state(1).place_point
print('Deliver with arm 1', target)
hs_context_6 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '05ca73d1d2c7afa51053690ae8a5caa24cb5e22b3c1a8f88011035ae76f8bb59'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_6, arg0=target, arg1=-1, arg2=1, arg6=0.5 * u, arg7=12, arg3=None, arg4=None, arg5=None))
print(robo.state(1))