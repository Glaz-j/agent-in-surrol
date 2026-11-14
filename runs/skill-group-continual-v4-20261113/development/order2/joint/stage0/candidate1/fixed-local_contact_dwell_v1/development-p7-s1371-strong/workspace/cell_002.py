u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
p1[2] += 0.16 * u
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to_both'], 'roles': {'move_to_both': ['xyz0', 'gripper0', 'xyz1', 'gripper1', 'target_angle0', 'target_angle1', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 2, 'has_grip': False, 'has_both': True, 'key': 'b4144bd20e12b4848a3e40176b074c9d80f9d72c6d4c5b668b151dd691638ee1'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print('handoff travel', p0, p1)
print(hs_call_move_to_both(hs_context_0, arg0=p0.tolist(), arg1=-1, arg2=p1.tolist(), arg3=1, arg4=-math.pi / 6, arg5=-math.pi / 6, arg7=0.5 * u, arg8=15, arg6=None))
print(robo.state(0))
print(robo.state(1))