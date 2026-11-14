hs_context_2 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '208af203fd078384eecb60923c8672298dc96f3ae10492e92e3bc8fc270212fc'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_2, arg0=False, arg1=0, arg2=2))
hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 5, 'has_grip': False, 'has_both': False, 'key': 'e1fb684a6efdfd91533d46856e4b5178febbd6209602b2865facb0864cfccc26'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
r0 = np.array(robo.state(0).tip_pos)
r0[0] -= 0.1
print(hs_call_move_to(hs_context_3, arg0=r0.tolist(), arg1=1, arg2=0, arg6=0.5 * u, arg7=6, arg3=None, arg4=None, arg5=None))
print(robo.state(0))
print(robo.state(1))