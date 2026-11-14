hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '208af203fd078384eecb60923c8672298dc96f3ae10492e92e3bc8fc270212fc'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_3, arg0=False, arg1=0, arg2=2))
r0 = np.array(robo.state(0).tip_pos)
hs_context_4 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 2, 'has_grip': False, 'has_both': False, 'key': '60f39c368ec15b6e79d54e2579f6acb8c0f044bed4d6fd79f7e5a44eb75bdec8'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
r0[0] -= 0.1
print(hs_call_move_to(hs_context_4, arg0=r0.tolist(), arg1=1, arg2=0, arg6=0.5 * u, arg7=6, arg3=None, arg4=None, arg5=None))
print(robo.state(0))
print(robo.state(1))