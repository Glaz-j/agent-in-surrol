hs_context_4 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to', 'move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 2, 'statement_count': 6, 'has_grip': False, 'has_both': False, 'key': '124529840b0b5eb28c61ef800f14d8c7fdcf96d556e74ef3f8f58abd735e20c8'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
r1 = robo.state(1)
print(hs_call_move_to(hs_context_4, arg0=[r1.tip_pos[0], r1.tip_pos[1], 3.725], arg1=1, arg2=1, arg6=0.05, arg7=2, arg3=None, arg4=None, arg5=None))
s = robo.state(0)
dest = s.place_point
print(hs_call_move_to(hs_context_4, arg0=[dest[0], dest[1], s.tip_pos[2]], arg1=-1, arg2=0, arg6=0.035, arg7=7, arg3=None, arg4=None, arg5=None))
print(robo.state(0))