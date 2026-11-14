handoff = np.array(robo.state(0).grasp_point)
hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to', 'move_to', 'set_gripper'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 3, 'statement_count': 3, 'has_grip': True, 'has_both': False, 'key': '391f05f1763cc32345d9ab9a417a3bb683c79697a6f33ddc89f0fe32a8a33813'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_3, arg0=[handoff[0], handoff[1], 3.725], arg1=1, arg2=0, arg3=robo.state(0).object_yaw + math.pi, arg6=0.05, arg7=3, arg4=None, arg5=None))
print(hs_call_move_to(hs_context_3, arg0=handoff, arg1=1, arg2=0, arg6=0.02, arg7=3, arg3=None, arg4=None, arg5=None))
print(hs_call_set_gripper(hs_context_3, arg0=True, arg1=0, arg2=3))
hs_context_4 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '017f9f712b8d9513e78837e85c0d14d4d308da38dcd2da2166269cf20584b77b'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_set_gripper(hs_context_4, arg0=False, arg1=1, arg2=2))
print(robo.state(0))