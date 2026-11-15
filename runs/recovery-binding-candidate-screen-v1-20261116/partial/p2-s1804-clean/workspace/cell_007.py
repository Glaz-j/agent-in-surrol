p1 = pl_observe(1).tip_pos
pl_memory_before = {'p1': np.asarray(p1, dtype=float).tolist()}
pl_memory_shadow_0 = pl_observe(1).tip_pos
pl_memory_fresh = {'p1': np.asarray(pl_memory_shadow_0, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_binding_operations, pl_binding_by_name = pl_online_decide(pl_memory_before, pl_memory_fresh, ['p1'], ['p1'], True, True, pl_clock[0], robo.world_scale, pl_online_used, {'schema': 'canonical-binding-context-v1', 'private_roots': ['p1'], 'descriptors': [{'observation_object': False, 'direct_field': 'tip_pos', 'origin_fields': ['tip_pos'], 'operators': [], 'coordinate_reads': [], 'dependencies': [], 'observation_dependencies': [], 'current_roles': ['target_x', 'target_y'], 'suffix_direct_roles': [], 'intervening_motion_statements': 0}], 'single_arm_motion': True, 'open_command': True, 'limitations': 'Syntactic dependencies and direct uses, not inferred intent; suffix uses stop at rebinding.'})
print('BINDING_POLICY_SITE ' + json.dumps({'statement': 33, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'operations': pl_binding_operations}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'p1' in pl_online_selected:
    p1 = pl_binding_commit(p1, pl_memory_shadow_0, pl_binding_by_name['p1'])
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 33, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'p1': np.asarray(p1, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([p1[0], p1[1], 3.725], 1, arm=1, step_clip=0.04, max_steps=2))
p = pl_observe(0).place_point
pl_memory_before = {'p': np.asarray(p, dtype=float).tolist()}
pl_memory_shadow_0 = pl_observe(0).place_point
pl_memory_fresh = {'p': np.asarray(pl_memory_shadow_0, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_binding_operations, pl_binding_by_name = pl_online_decide(pl_memory_before, pl_memory_fresh, ['p'], ['p'], True, False, pl_clock[0], robo.world_scale, pl_online_used, {'schema': 'canonical-binding-context-v1', 'private_roots': ['p'], 'descriptors': [{'observation_object': False, 'direct_field': 'place_point', 'origin_fields': ['place_point'], 'operators': [], 'coordinate_reads': [], 'dependencies': [], 'observation_dependencies': [], 'current_roles': ['target_x', 'target_y'], 'suffix_direct_roles': [], 'intervening_motion_statements': 0}], 'single_arm_motion': True, 'open_command': False, 'limitations': 'Syntactic dependencies and direct uses, not inferred intent; suffix uses stop at rebinding.'})
print('BINDING_POLICY_SITE ' + json.dumps({'statement': 35, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'operations': pl_binding_operations}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'p' in pl_online_selected:
    p = pl_binding_commit(p, pl_memory_shadow_0, pl_binding_by_name['p'])
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 35, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'p': np.asarray(p, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([p[0], p[1], 3.69066], -1, arm=0, step_clip=0.035, max_steps=5))
print(pl_observe(0))
print(pl_grip(False, arm=0, steps=6))
print(pl_observe(0))