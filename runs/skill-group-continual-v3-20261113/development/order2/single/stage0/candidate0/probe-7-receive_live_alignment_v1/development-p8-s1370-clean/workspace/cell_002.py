hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to_both'], 'roles': {'move_to_both': ['xyz0', 'gripper0', 'xyz1', 'gripper1', 'target_angle0', 'target_angle1', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 6, 'has_grip': False, 'has_both': True, 'key': '2efaa3e4977c4ed3e4dabb45b958370303e4b3a5b146e26ef0a1b1fb251ecf78'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
u = 0.05
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
hover1 = g1 + np.array([0, 0, 0.1])
hover0 = [s0.grasp_point[0], 0.016, 3.725]
print(hs_call_move_to_both(hs_context_0, arg0=hover0, arg1=1, arg2=hover1, arg3=1, arg4=s0.object_yaw + math.pi, arg5=s1.object_yaw, arg7=0.05, arg8=8, arg6=None))