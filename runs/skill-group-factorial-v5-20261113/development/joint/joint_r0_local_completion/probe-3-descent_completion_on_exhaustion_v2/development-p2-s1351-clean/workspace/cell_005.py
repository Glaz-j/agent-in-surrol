live = robo.state(0)
hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to', 'move_to', 'set_gripper'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 3, 'statement_count': 4, 'has_grip': True, 'has_both': False, 'key': '5482c334a3e65a43304f21f74de8137ad02d8714ff5e0731f164dbf761635a80'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
grab0 = np.array(live.grasp_point)
print(hs_call_move_to(hs_context_3, arg0=[grab0[0], grab0[1], 3.725], arg1=1, arg2=0, arg3=live.object_yaw + math.pi, arg6=0.05, arg7=3, arg4=None, arg5=None))
print(hs_call_move_to(hs_context_3, arg0=grab0.tolist(), arg1=1, arg2=0, arg6=0.02, arg7=3, arg3=None, arg4=None, arg5=None))
print(hs_call_set_gripper(hs_context_3, arg0=True, arg1=0, arg2=3))
hs_context_4 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '017f9f712b8d9513e78837e85c0d14d4d308da38dcd2da2166269cf20584b77b'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_4, arg0=False, arg1=1, arg2=2))
print(robo.state(0))
print(robo.state(1))