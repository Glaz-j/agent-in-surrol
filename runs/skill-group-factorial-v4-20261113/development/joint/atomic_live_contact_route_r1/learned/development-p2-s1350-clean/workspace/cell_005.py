live = robo.state(0)
grab0 = np.array(live.grasp_point)
hs_context_5 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '2847cbdc591a155ea506aa16a750d14e426e72cadf5e13ef2158aaa2cae9e03a'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_5, arg0=[grab0[0], grab0[1], 3.725], arg1=1, arg2=0, arg3=live.object_yaw + math.pi, arg6=0.05, arg7=3, arg4=None, arg5=None))
hs_context_6 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '2847cbdc591a155ea506aa16a750d14e426e72cadf5e13ef2158aaa2cae9e03a'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_6, arg0=grab0.tolist(), arg1=1, arg2=0, arg6=0.02, arg7=3, arg3=None, arg4=None, arg5=None))
hs_context_7 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '208af203fd078384eecb60923c8672298dc96f3ae10492e92e3bc8fc270212fc'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_7, arg0=True, arg1=0, arg2=3))
hs_context_8 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '208af203fd078384eecb60923c8672298dc96f3ae10492e92e3bc8fc270212fc'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_8, arg0=False, arg1=1, arg2=2))
print(robo.state(0))
print(robo.state(1))