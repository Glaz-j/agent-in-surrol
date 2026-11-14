g1 = np.array(robo.state(1).grasp_point)
hs_context_1 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to', 'move_to', 'set_gripper'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps'], 'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 3, 'statement_count': 6, 'has_grip': True, 'has_both': False, 'key': '83742a28caf89f42ac7ccb94cbdad9a99bb55ee6d03d9416b0b5aee612f999ac'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
hover = g1.copy()
hover[2] += 0.16 * u
print(hs_call_move_to(hs_context_1, arg0=hover.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None))
print(hs_call_move_to(hs_context_1, arg0=g1.tolist(), arg1=1, arg2=1, arg4=-math.pi / 6, arg6=0.5 * u, arg7=3, arg3=None, arg5=None))
print(hs_call_set_gripper(hs_context_1, arg0=True, arg1=1, arg2=4))
print(robo.state(1))