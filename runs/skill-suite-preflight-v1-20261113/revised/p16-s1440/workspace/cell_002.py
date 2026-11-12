u = 0.05
g0 = np.array(s0.grasp_point)
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
handoff_y = -0.025
hover0 = [g0[0], g0[1] + handoff_y - g1[1], 3.725]
hover1 = g1 + np.array([0, 0, 0.1])
a0 = s0.object_yaw + math.pi
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to_both'], 'roles': {'move_to_both': ['xyz0', 'gripper0', 'xyz1', 'gripper1', 'target_angle0', 'target_angle1', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 4, 'has_grip': False, 'has_both': True, 'key': '05b9a659f1133ad9420a5b7149c0a70dce2230c723dca9d3a84ce1dd8e40006e'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
a1 = s1.object_yaw
print(hs_call_move_to_both(hs_context_0, arg0=hover0, arg1=1, arg2=hover1, arg3=1, arg4=a0, arg5=a1, arg7=0.05, arg8=9, arg6=None))
print(robo.state(0))
print(robo.state(1))