hs_context_2 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['set_gripper', 'move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 2, 'statement_count': 5, 'has_grip': True, 'has_both': False, 'key': 'c2813303002050dae70f35aaeb04a6505564e1b4a0dbb595e0115d8ce2f0aa27'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_2, arg0=False, arg1=0, arg2=2))
ret = np.array(robo.state(0).tip_pos) + [-0.075, 0, 0]
print(hs_call_move_to(hs_context_2, arg0=ret.tolist(), arg1=1, arg2=0, arg6=0.025, arg7=4, arg3=None, arg4=None, arg5=None))
print(robo.state(0))
print(robo.state(1))