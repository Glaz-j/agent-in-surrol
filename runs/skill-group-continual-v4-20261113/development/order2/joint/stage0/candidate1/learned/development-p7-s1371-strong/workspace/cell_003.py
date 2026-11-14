g1 = np.array(robo.state(1).grasp_point)
hs_context_1 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 2, 'statement_count': 4, 'has_grip': False, 'has_both': False, 'key': '10100f1266cf31d8de53cc207bf6ba20fdd9cc9db63b69793aa37371d8b7ec12'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
hover = g1.copy()
hover[2] += 0.16 * u
print(hs_call_move_to(hs_context_1, arg0=hover.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None))
print(hs_call_move_to(hs_context_1, arg0=g1.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None))
hs_context_2 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '208af203fd078384eecb60923c8672298dc96f3ae10492e92e3bc8fc270212fc'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_2, arg0=True, arg1=1, arg2=4))
print(robo.state(1))