u = 0.05
g0 = np.array(s0.grasp_point)
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
handoff1 = np.array([g1[0], -0.025, high])
hover0 = g0 + (handoff1 - g1)
hover0[2] = 3.725
hover1 = g1 + np.array([0, 0, 0.08])
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to_both'], 'roles': {'move_to_both': ['xyz0', 'gripper0', 'xyz1', 'gripper1', 'target_angle0', 'target_angle1', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 4, 'has_grip': False, 'has_both': True, 'key': '21636beb53cd0716324971aa0111353d50f211c36e1573fc3d71c682fb210a25'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
yaw0 = s0.object_yaw + math.pi
yaw1 = s1.object_yaw
print('plan', hover0, hover1, handoff1)
print(hs_call_move_to_both(hs_context_0, arg0=hover0.tolist(), arg1=1, arg2=hover1.tolist(), arg3=1, arg4=yaw0, arg5=yaw1, arg7=0.05, arg8=9, arg6=None))
print(robo.state(1))