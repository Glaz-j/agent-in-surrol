hs_context_2 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['set_gripper', 'move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 2, 'statement_count': 6, 'has_grip': True, 'has_both': False, 'key': '49f93bc0553740c2262c0cf0105dcc5b3896a24fe10179cc588a62cc68538811'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_2, arg0=False, arg1=0, arg2=2))
r0 = np.array(robo.state(0).tip_pos)
r0[0] -= 0.075
print(hs_call_move_to(hs_context_2, arg0=r0.tolist(), arg1=1, arg2=0, arg6=0.5 * u, arg7=5, arg3=None, arg4=None, arg5=None))
print(robo.state(0))
print(robo.state(1))