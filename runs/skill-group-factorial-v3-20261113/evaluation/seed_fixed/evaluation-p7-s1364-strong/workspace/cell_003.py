hs_context_1 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 4, 'has_grip': False, 'has_both': False, 'key': '2b375a1e5ef1c766fa6aa8f59f6ea97bc342fc360df384873dc183746051469a'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
g1 = np.array(robo.state(1).grasp_point)
hover = g1.copy()
hover[2] += 0.16 * u
print(hs_call_move_to(hs_context_1, arg0=hover.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None))
hs_context_2 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to', 'set_gripper'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 2, 'statement_count': 3, 'has_grip': True, 'has_both': False, 'key': 'e61882f601f8e0ee6a9fa9358f3b25e08aa7f930eac43bd378f3818d87688f9c'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_2, arg0=g1.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None))
print(hs_call_set_gripper(hs_context_2, arg0=True, arg1=1, arg2=4))
print(robo.state(1))