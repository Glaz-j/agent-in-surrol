pl_memory_before = {'g1': np.asarray(g1, dtype=float).tolist(), 'handoff1': np.asarray(handoff1, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 's1': {'step': s1.step, 'steps_left': s1.steps_left, 'arm': s1.arm, 'n_arms': s1.n_arms, 'holding': s1.holding, 'tip_pos': s1.tip_pos, 'tip_euler': s1.tip_euler, 'jaw_opening': s1.jaw_opening, 'object_pos': s1.object_pos, 'object_yaw': s1.object_yaw, 'grasp_point': s1.grasp_point, 'desired_goal': s1.desired_goal, 'place_point': s1.place_point}}
pl_memory_shadow_3 = pl_observe(1)
pl_memory_shadow_0 = np.array(pl_memory_shadow_3.grasp_point)
pl_memory_shadow_2 = pl_memory_shadow_0[2] + 3 * u
pl_memory_shadow_1 = np.array([pl_memory_shadow_0[0], -0.025, pl_memory_shadow_2])
pl_memory_fresh = {'g1': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 'handoff1': np.asarray(pl_memory_shadow_1, dtype=float).tolist(), 'high': np.asarray(pl_memory_shadow_2, dtype=float).tolist(), 's1': {'step': pl_memory_shadow_3.step, 'steps_left': pl_memory_shadow_3.steps_left, 'arm': pl_memory_shadow_3.arm, 'n_arms': pl_memory_shadow_3.n_arms, 'holding': pl_memory_shadow_3.holding, 'tip_pos': pl_memory_shadow_3.tip_pos, 'tip_euler': pl_memory_shadow_3.tip_euler, 'jaw_opening': pl_memory_shadow_3.jaw_opening, 'object_pos': pl_memory_shadow_3.object_pos, 'object_yaw': pl_memory_shadow_3.object_yaw, 'grasp_point': pl_memory_shadow_3.grasp_point, 'desired_goal': pl_memory_shadow_3.desired_goal, 'place_point': pl_memory_shadow_3.place_point}}
print('JOINT_STATE_SITE ' + json.dumps({'statement': 21, 'checkpoint': 2, 'step': pl_clock[0], 'repair_invocations_before': pl_repair_count[0]}, sort_keys=True))
g1 = pl_memory_shadow_0
handoff1 = pl_memory_shadow_1
high = pl_memory_shadow_2
s1 = pl_memory_shadow_3
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 21, 'selected_roots': ['g1', 'handoff1', 'high', 's1'], 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'g1': np.asarray(g1, dtype=float).tolist(), 'handoff1': np.asarray(handoff1, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 's1': {'step': s1.step, 'steps_left': s1.steps_left, 'arm': s1.arm, 'n_arms': s1.n_arms, 'holding': s1.holding, 'tip_pos': s1.tip_pos, 'tip_euler': s1.tip_euler, 'jaw_opening': s1.jaw_opening, 'object_pos': s1.object_pos, 'object_yaw': s1.object_yaw, 'grasp_point': s1.grasp_point, 'desired_goal': s1.desired_goal, 'place_point': s1.place_point}}}, sort_keys=True))
print(pl_move(handoff1.tolist(), -1, arm=1, step_clip=0.035, max_steps=8))
print(pl_observe(0))
print(pl_observe(1))