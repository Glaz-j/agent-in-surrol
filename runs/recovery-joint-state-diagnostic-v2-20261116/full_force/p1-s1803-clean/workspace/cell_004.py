p = pl_observe().place_point
pl_memory_before = {'g': np.asarray(g, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 'p': np.asarray(p, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist()}
pl_memory_shadow_3 = pl_observe()
pl_memory_shadow_4 = 0.01 * pl_memory_shadow_3.world_scale
pl_memory_shadow_0 = np.array(pl_memory_shadow_3.grasp_point)
pl_memory_shadow_1 = pl_memory_shadow_0[2] + 3.5 * pl_memory_shadow_4
pl_memory_shadow_2 = pl_observe().place_point
pl_memory_fresh = {'g': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 'high': np.asarray(pl_memory_shadow_1, dtype=float).tolist(), 'p': np.asarray(pl_memory_shadow_2, dtype=float).tolist(), 's': {'step': pl_memory_shadow_3.step, 'steps_left': pl_memory_shadow_3.steps_left, 'arm': pl_memory_shadow_3.arm, 'n_arms': pl_memory_shadow_3.n_arms, 'holding': pl_memory_shadow_3.holding, 'tip_pos': pl_memory_shadow_3.tip_pos, 'tip_euler': pl_memory_shadow_3.tip_euler, 'jaw_opening': pl_memory_shadow_3.jaw_opening, 'object_pos': pl_memory_shadow_3.object_pos, 'object_yaw': pl_memory_shadow_3.object_yaw, 'grasp_point': pl_memory_shadow_3.grasp_point, 'desired_goal': pl_memory_shadow_3.desired_goal, 'place_point': pl_memory_shadow_3.place_point}, 'u': np.asarray(pl_memory_shadow_4, dtype=float).tolist()}
print('JOINT_STATE_SITE ' + json.dumps({'statement': 14, 'checkpoint': 3, 'step': pl_clock[0], 'repair_invocations_before': pl_repair_count[0]}, sort_keys=True))
g = pl_memory_shadow_0
high = pl_memory_shadow_1
p = pl_memory_shadow_2
s = pl_memory_shadow_3
u = pl_memory_shadow_4
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 14, 'selected_roots': ['g', 'high', 'p', 's', 'u'], 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'g': np.asarray(g, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 'p': np.asarray(p, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=9))
if not robo.done:
    print(pl_grip(False, steps=6))
print(pl_observe())