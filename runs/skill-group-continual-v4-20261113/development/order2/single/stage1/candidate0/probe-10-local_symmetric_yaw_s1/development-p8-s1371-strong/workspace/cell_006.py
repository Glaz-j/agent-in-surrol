r1 = robo.state(1)
hs_context_9 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '05ca73d1d2c7afa51053690ae8a5caa24cb5e22b3c1a8f88011035ae76f8bb59'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_9, arg0=[r1.tip_pos[0], r1.tip_pos[1], 3.725], arg1=1, arg2=1, arg6=0.05, arg7=2, arg3=None, arg4=None, arg5=None))
s = robo.state(0)
dest = s.place_point
hs_context_10 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '05ca73d1d2c7afa51053690ae8a5caa24cb5e22b3c1a8f88011035ae76f8bb59'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_10, arg0=[dest[0], dest[1], s.tip_pos[2]], arg1=-1, arg2=0, arg6=0.035, arg7=7, arg3=None, arg4=None, arg5=None))
print(robo.state(0))