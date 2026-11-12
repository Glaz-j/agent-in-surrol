hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 4, 'has_grip': False, 'has_both': False, 'key': '2b375a1e5ef1c766fa6aa8f59f6ea97bc342fc360df384873dc183746051469a'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
target = robo.state(1).place_point
print('Deliver with arm 1', target)
print(hs_call_move_to(hs_context_3, arg0=target, arg1=-1, arg2=1, arg6=0.5 * u, arg7=12, arg3=None, arg4=None, arg5=None))
print(robo.state(1))