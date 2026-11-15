p1 = pl_observe(1).tip_pos
pl_memory_before = {'p1': np.asarray(p1, dtype=float).tolist()}
pl_memory_shadow_0 = pl_observe(1).tip_pos
pl_memory_fresh = {'p1': np.asarray(pl_memory_shadow_0, dtype=float).tolist()}
print('JOINT_STATE_SITE ' + json.dumps({'statement': 33, 'checkpoint': 5, 'step': pl_clock[0], 'repair_invocations_before': pl_repair_count[0], 'before': pl_memory_before, 'fresh': pl_memory_fresh}, sort_keys=True))
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 33, 'selected_roots': [], 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'p1': np.asarray(p1, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([p1[0], p1[1], 3.725], 1, arm=1, step_clip=0.04, max_steps=2))
p = pl_observe(0).place_point
pl_memory_before = {'p': np.asarray(p, dtype=float).tolist()}
pl_memory_shadow_0 = pl_observe(0).place_point
pl_memory_fresh = {'p': np.asarray(pl_memory_shadow_0, dtype=float).tolist()}
print('JOINT_STATE_SITE ' + json.dumps({'statement': 35, 'checkpoint': 6, 'step': pl_clock[0], 'repair_invocations_before': pl_repair_count[0], 'before': pl_memory_before, 'fresh': pl_memory_fresh}, sort_keys=True))
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 35, 'selected_roots': [], 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'p': np.asarray(p, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([p[0], p[1], 3.69066], -1, arm=0, step_clip=0.035, max_steps=5))
print(pl_observe(0))
print(pl_grip(False, arm=0, steps=6))
print(pl_observe(0))