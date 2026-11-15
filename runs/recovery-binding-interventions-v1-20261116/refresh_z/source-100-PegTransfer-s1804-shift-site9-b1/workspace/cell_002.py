s = pl_observe()
print(s)
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
high = g[2] + 3.5 * u
place = np.array(s.place_point)
yaw = s.object_yaw
print('Plan: hover/turn ~10 steps, descend ~9, close 4, lift ~9, carry ~3, release 6; high=', high)
pl_memory_before = {'g': np.asarray(g, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist(), 'yaw': np.asarray(yaw, dtype=float).tolist()}
pl_memory_shadow_1 = pl_observe()
pl_memory_shadow_0 = np.array(pl_memory_shadow_1.grasp_point)
pl_memory_shadow_2 = 0.01 * pl_memory_shadow_1.world_scale
pl_memory_shadow_3 = pl_memory_shadow_1.object_yaw
pl_memory_fresh = {'g': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 's': {'step': pl_memory_shadow_1.step, 'steps_left': pl_memory_shadow_1.steps_left, 'arm': pl_memory_shadow_1.arm, 'n_arms': pl_memory_shadow_1.n_arms, 'holding': pl_memory_shadow_1.holding, 'tip_pos': pl_memory_shadow_1.tip_pos, 'tip_euler': pl_memory_shadow_1.tip_euler, 'jaw_opening': pl_memory_shadow_1.jaw_opening, 'object_pos': pl_memory_shadow_1.object_pos, 'object_yaw': pl_memory_shadow_1.object_yaw, 'grasp_point': pl_memory_shadow_1.grasp_point, 'desired_goal': pl_memory_shadow_1.desired_goal, 'place_point': pl_memory_shadow_1.place_point}, 'u': np.asarray(pl_memory_shadow_2, dtype=float).tolist(), 'yaw': np.asarray(pl_memory_shadow_3, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_binding_operations, pl_binding_by_name = pl_online_decide(pl_memory_before, pl_memory_fresh, ['g'], ['g', 's', 'u', 'yaw'], True, True, pl_clock[0], robo.world_scale, pl_online_used, {'schema': 'canonical-binding-context-v1', 'private_roots': ['s', 'g', 'u', 'yaw'], 'descriptors': [{'observation_object': True, 'direct_field': None, 'origin_fields': [], 'operators': [], 'coordinate_reads': [], 'dependencies': [], 'observation_dependencies': [0], 'current_roles': [], 'suffix_direct_roles': [], 'intervening_motion_statements': 0}, {'observation_object': False, 'direct_field': 'grasp_point', 'origin_fields': ['grasp_point'], 'operators': [], 'coordinate_reads': [], 'dependencies': [0], 'observation_dependencies': [0], 'current_roles': ['target_x', 'target_y', 'target_z'], 'suffix_direct_roles': ['target_vector', 'target_x', 'target_y'], 'intervening_motion_statements': 0}, {'observation_object': False, 'direct_field': None, 'origin_fields': ['world_scale'], 'operators': ['Mult'], 'coordinate_reads': [], 'dependencies': [0], 'observation_dependencies': [0], 'current_roles': ['argument_step_clip', 'target_z'], 'suffix_direct_roles': ['argument_step_clip'], 'intervening_motion_statements': 0}, {'observation_object': False, 'direct_field': 'object_yaw', 'origin_fields': ['object_yaw'], 'operators': [], 'coordinate_reads': [], 'dependencies': [0], 'observation_dependencies': [0], 'current_roles': ['argument_target_yaw'], 'suffix_direct_roles': ['argument_target_yaw'], 'intervening_motion_statements': 0}], 'single_arm_motion': True, 'open_command': True, 'limitations': 'Syntactic dependencies and direct uses, not inferred intent; suffix uses stop at rebinding.'}, ['keep', 'keep', 'keep', 'keep'])
print('BINDING_POLICY_SITE ' + json.dumps({'statement': 8, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'operations': pl_binding_operations}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'g' in pl_online_selected:
    g = pl_binding_commit(g, pl_memory_shadow_0, pl_binding_by_name['g'])
if 's' in pl_online_selected:
    s = pl_binding_commit(s, pl_memory_shadow_1, pl_binding_by_name['s'])
if 'u' in pl_online_selected:
    u = pl_binding_commit(u, pl_memory_shadow_2, pl_binding_by_name['u'])
if 'yaw' in pl_online_selected:
    yaw = pl_binding_commit(yaw, pl_memory_shadow_3, pl_binding_by_name['yaw'])
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 8, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'g': np.asarray(g, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist(), 'yaw': np.asarray(yaw, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([g[0], g[1], g[2] + 2.5 * u], gripper=1, target_yaw=yaw, step_clip=0.8 * u, max_steps=14))