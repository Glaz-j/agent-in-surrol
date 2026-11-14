hs_context_2 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 2, 'has_grip': False, 'has_both': False, 'key': 'bc04befbbb477f1bedc6a951999f80258c2aa450e5c95760e2674275ff95a64b'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
p = robo.state().place_point
print(hs_call_move_to(hs_context_2, arg0=[p[0], p[1], high], arg1=-1, arg6=0.8 * u, arg7=9, arg2=0, arg3=None, arg4=None, arg5=None))
if not robo.done:
    hs_context_3 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['set_gripper'], 'roles': {'set_gripper': ['close', 'arm', 'steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': True, 'has_both': False, 'key': '017f9f712b8d9513e78837e85c0d14d4d308da38dcd2da2166269cf20584b77b'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
    print(hs_call_set_gripper(hs_context_3, arg0=False, arg2=6, arg1=0))
print(robo.state())