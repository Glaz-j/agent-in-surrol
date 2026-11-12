hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to_both'], 'roles': {'move_to_both': ['xyz0', 'gripper0', 'xyz1', 'gripper1', 'target_angle0', 'target_angle1', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 8, 'has_grip': False, 'has_both': True, 'key': '6e9e7dd3f5cd3c116db9b23adcc9babd687ec26b5fd23fdf4a6f84b943c22642'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
s0 = robo.state(0)
s1 = robo.state(1)
u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
print('Handoff alignment; estimated 11 steps, then descend/close/release and delivery ~20 more.')
print(hs_call_move_to_both(hs_context_0, arg0=p0.tolist(), arg1=-1, arg2=(p1 + [0, 0, 0.16 * u]).tolist(), arg3=1, arg4=-math.pi / 6, arg5=-math.pi / 6, arg7=0.5 * u, arg8=14, arg6=None))
print(robo.state(0))
print(robo.state(1))