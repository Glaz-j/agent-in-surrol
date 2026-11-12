hs_context_4 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to', 'move_to', 'set_gripper'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 3, 'statement_count': 7, 'has_grip': True, 'has_both': False, 'key': 'f8d1fdf0348d19d58d5eeb0cd133ff6932b4eae16beee6f3e537e912c3eb5294'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
p1 = robo.state(1).tip_pos
print(hs_call_move_to(hs_context_4, arg0=[p1[0], p1[1], 3.725], arg1=1, arg2=1, arg6=0.04, arg7=2, arg3=None, arg4=None, arg5=None))
p = robo.state(0).place_point
print(hs_call_move_to(hs_context_4, arg0=[p[0], p[1], 3.69066], arg1=-1, arg2=0, arg6=0.035, arg7=5, arg3=None, arg4=None, arg5=None))
print(robo.state(0))
print(hs_call_set_gripper(hs_context_4, arg0=False, arg1=0, arg2=6))
print(robo.state(0))