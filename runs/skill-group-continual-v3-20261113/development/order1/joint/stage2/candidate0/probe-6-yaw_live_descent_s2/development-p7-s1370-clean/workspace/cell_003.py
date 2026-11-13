g1 = np.array(robo.state(1).grasp_point)
hover = g1.copy()
hover[2] += 0.16 * u
hs_context_1 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '05ca73d1d2c7afa51053690ae8a5caa24cb5e22b3c1a8f88011035ae76f8bb59'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_1, arg0=hover.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None))
hs_context_2 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '05ca73d1d2c7afa51053690ae8a5caa24cb5e22b3c1a8f88011035ae76f8bb59'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_2, arg0=g1.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None))
hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '017f9f712b8d9513e78837e85c0d14d4d308da38dcd2da2166269cf20584b77b'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_3, arg0=True, arg1=1, arg2=4))
print(robo.state(1))