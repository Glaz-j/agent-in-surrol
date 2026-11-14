p1 = robo.state(1).tip_pos
hs_context_9 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '05ca73d1d2c7afa51053690ae8a5caa24cb5e22b3c1a8f88011035ae76f8bb59'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_9, arg0=[p1[0], p1[1], 3.725], arg1=1, arg2=1, arg6=0.04, arg7=2, arg3=None, arg4=None, arg5=None))
p = robo.state(0).place_point
hs_context_10 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '05ca73d1d2c7afa51053690ae8a5caa24cb5e22b3c1a8f88011035ae76f8bb59'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_10, arg0=[p[0], p[1], 3.69066], arg1=-1, arg2=0, arg6=0.035, arg7=5, arg3=None, arg4=None, arg5=None))
print(robo.state(0))
hs_context_11 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '017f9f712b8d9513e78837e85c0d14d4d308da38dcd2da2166269cf20584b77b'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_11, arg0=False, arg1=0, arg2=6))
print(robo.state(0))