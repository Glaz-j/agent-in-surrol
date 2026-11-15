gnew = np.array(pl_observe(0).grasp_point)
pl_memory_before = {'gnew': np.asarray(gnew, dtype=float).tolist()}
pl_memory_shadow_0 = np.array(pl_observe(0).grasp_point)
pl_memory_fresh = {'gnew': np.asarray(pl_memory_shadow_0, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['gnew'], ['gnew'], True, True, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 22, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'gnew' in pl_online_selected:
    gnew = pl_memory_shadow_0
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 22, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'gnew': np.asarray(gnew, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([gnew[0], gnew[1], 3.724], 1, arm=0, step_clip=0.05, max_steps=2))
pl_memory_before = {'gnew': np.asarray(gnew, dtype=float).tolist()}
pl_memory_shadow_0 = np.array(pl_observe(0).grasp_point)
pl_memory_fresh = {'gnew': np.asarray(pl_memory_shadow_0, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['gnew'], ['gnew'], True, True, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 23, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'gnew' in pl_online_selected:
    gnew = pl_memory_shadow_0
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 23, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'gnew': np.asarray(gnew, dtype=float).tolist()}}, sort_keys=True))
print(pl_move(gnew.tolist(), 1, arm=0, step_clip=0.02, max_steps=4))
print(pl_grip(True, arm=0, steps=3))
print(pl_grip(False, arm=1, steps=2))
print(pl_observe(0))
print(pl_observe(1))