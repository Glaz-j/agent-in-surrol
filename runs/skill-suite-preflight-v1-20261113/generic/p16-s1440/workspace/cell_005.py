hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to', 'move_to', 'set_gripper'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 3, 'statement_count': 7, 'has_grip': True, 'has_both': False, 'key': 'f8d1fdf0348d19d58d5eeb0cd133ff6932b4eae16beee6f3e537e912c3eb5294'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
sg = robo.state(0)
receive = np.array(sg.grasp_point)
print(hs_call_move_to(hs_context_3, arg0=[receive[0], receive[1], 3.725], arg1=1, arg2=0, arg3=sg.object_yaw + math.pi, arg6=0.05, arg7=4, arg4=None, arg5=None))
print(hs_call_move_to(hs_context_3, arg0=receive, arg1=1, arg2=0, arg6=0.02, arg7=4, arg3=None, arg4=None, arg5=None))
print(hs_call_set_gripper(hs_context_3, arg0=True, arg1=0, arg2=3))
print(robo.state(0))
print(robo.state(1))