r1 = np.array(pl_observe(1).tip_pos)
r1[2] = 3.724
pl_memory_before = {'r1': np.asarray(r1, dtype=float).tolist()}
pl_memory_shadow_0 = np.array(pl_observe(1).tip_pos)
pl_memory_shadow_0[2] = 3.724
pl_memory_fresh = {'r1': np.asarray(pl_memory_shadow_0, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, [], ['r1'], True, True, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 30, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'r1' in pl_online_selected:
    r1 = pl_memory_shadow_0
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 30, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'r1': np.asarray(r1, dtype=float).tolist()}}, sort_keys=True))
print(pl_move(r1.tolist(), 1, arm=1, step_clip=0.05, max_steps=3))
p = pl_observe(0).place_point
pl_memory_before = {'p': np.asarray(p, dtype=float).tolist()}
pl_memory_shadow_0 = pl_observe(0).place_point
pl_memory_fresh = {'p': np.asarray(pl_memory_shadow_0, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['p'], ['p'], True, False, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 32, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'p' in pl_online_selected:
    p = pl_memory_shadow_0
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 32, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'p': np.asarray(p, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([p[0], p[1], 3.69023], -1, arm=0, step_clip=0.035, max_steps=6))
print(pl_observe(0))