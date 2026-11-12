hs_context_1 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to', 'set_gripper', 'move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 3, 'statement_count': 5, 'has_grip': True, 'has_both': False, 'key': '056c0d17b9d5f130618b93845d04914aaa0b4315cee03d347999e7584a200fb6'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print('Descend', hs_call_move_to(hs_context_1, arg0=g.tolist(), arg1=1, arg3=s.object_yaw, arg6=0.3 * u, arg7=12, arg2=0, arg4=None, arg5=None))
print('Close', hs_call_set_gripper(hs_context_1, arg0=True, arg2=4, arg1=0))
high = g[2] + 3.5 * u
print('Lift', hs_call_move_to(hs_context_1, arg0=[g[0], g[1], high], arg1=-1, arg7=12, arg2=0, arg3=None, arg4=None, arg5=None, arg6=None))
print(robo.state())