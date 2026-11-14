hs_context_2 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 2, 'has_grip': False, 'has_both': False, 'key': '60f39c368ec15b6e79d54e2579f6acb8c0f044bed4d6fd79f7e5a44eb75bdec8'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
p = robo.state().place_point
print(hs_call_move_to(hs_context_2, arg0=[p[0], p[1], high], arg1=-1, arg6=0.8 * u, arg7=9, arg2=0, arg3=None, arg4=None, arg5=None))
if not robo.done:
    hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '208af203fd078384eecb60923c8672298dc96f3ae10492e92e3bc8fc270212fc'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
    print(hs_call_set_gripper(hs_context_3, arg0=False, arg2=6, arg1=0))
print(robo.state())