r1 = robo.state(1)
hs_context_9 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '2847cbdc591a155ea506aa16a750d14e426e72cadf5e13ef2158aaa2cae9e03a'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_9, arg0=[r1.tip_pos[0], r1.tip_pos[1], 3.725], arg1=1, arg2=1, arg6=0.05, arg7=2, arg3=None, arg4=None, arg5=None))
s = robo.state(0)
hs_context_10 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 2, 'has_grip': False, 'has_both': False, 'key': '60f39c368ec15b6e79d54e2579f6acb8c0f044bed4d6fd79f7e5a44eb75bdec8'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
dest = s.place_point
print(hs_call_move_to(hs_context_10, arg0=[dest[0], dest[1], s.tip_pos[2]], arg1=-1, arg2=0, arg6=0.035, arg7=7, arg3=None, arg4=None, arg5=None))
print(robo.state(0))