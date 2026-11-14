hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to', 'set_gripper'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 4, 'statement_count': 6, 'has_grip': True, 'has_both': False, 'key': 'e0dba6bac553e3b364dea84cc23758a5127a85a16f198922b48d28f64cbb529b'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
live = robo.state(0)
grab0 = np.array(live.grasp_point)
print(hs_call_move_to(hs_context_3, arg0=[grab0[0], grab0[1], 3.725], arg1=1, arg2=0, arg3=live.object_yaw + math.pi, arg6=0.05, arg7=3, arg4=None, arg5=None))
print(hs_call_move_to(hs_context_3, arg0=grab0.tolist(), arg1=1, arg2=0, arg6=0.02, arg7=3, arg3=None, arg4=None, arg5=None))
print(hs_call_set_gripper(hs_context_3, arg0=True, arg1=0, arg2=3))
print(hs_call_set_gripper(hs_context_3, arg0=False, arg1=1, arg2=2))
print(robo.state(0))
print(robo.state(1))