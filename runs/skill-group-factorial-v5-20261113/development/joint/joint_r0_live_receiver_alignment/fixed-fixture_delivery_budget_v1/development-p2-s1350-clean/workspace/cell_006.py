p1 = robo.state(1).tip_pos
hs_context_4 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 2, 'has_grip': False, 'has_both': False, 'key': '60f39c368ec15b6e79d54e2579f6acb8c0f044bed4d6fd79f7e5a44eb75bdec8'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_4, arg0=[p1[0], p1[1], 3.725], arg1=1, arg2=1, arg6=0.04, arg7=2, arg3=None, arg4=None, arg5=None))
p = robo.state(0).place_point
hs_context_5 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to', 'set_gripper'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 2, 'statement_count': 3, 'has_grip': True, 'has_both': False, 'key': 'a1313bc6acaa2c4640ca43bf71c9100bba9d7b2d5aac5b26fc7144e5430f6fdc'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_5, arg0=[p[0], p[1], 3.69066], arg1=-1, arg2=0, arg6=0.035, arg7=5, arg3=None, arg4=None, arg5=None))
print(robo.state(0))
print(hs_call_set_gripper(hs_context_5, arg0=False, arg1=0, arg2=6))
print(robo.state(0))