pl_memory_before = {'g1': np.asarray(g1, dtype=float).tolist(), 's1': {'step': s1.step, 'steps_left': s1.steps_left, 'arm': s1.arm, 'n_arms': s1.n_arms, 'holding': s1.holding, 'tip_pos': s1.tip_pos, 'tip_euler': s1.tip_euler, 'jaw_opening': s1.jaw_opening, 'object_pos': s1.object_pos, 'object_yaw': s1.object_yaw, 'grasp_point': s1.grasp_point, 'desired_goal': s1.desired_goal, 'place_point': s1.place_point}, 'yaw1': np.asarray(yaw1, dtype=float).tolist()}
pl_memory_shadow_1 = pl_observe(1)
pl_memory_shadow_0 = np.array(pl_memory_shadow_1.grasp_point)
pl_memory_shadow_2 = pl_memory_shadow_1.object_yaw
pl_memory_fresh = {'g1': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 's1': {'step': pl_memory_shadow_1.step, 'steps_left': pl_memory_shadow_1.steps_left, 'arm': pl_memory_shadow_1.arm, 'n_arms': pl_memory_shadow_1.n_arms, 'holding': pl_memory_shadow_1.holding, 'tip_pos': pl_memory_shadow_1.tip_pos, 'tip_euler': pl_memory_shadow_1.tip_euler, 'jaw_opening': pl_memory_shadow_1.jaw_opening, 'object_pos': pl_memory_shadow_1.object_pos, 'object_yaw': pl_memory_shadow_1.object_yaw, 'grasp_point': pl_memory_shadow_1.grasp_point, 'desired_goal': pl_memory_shadow_1.desired_goal, 'place_point': pl_memory_shadow_1.place_point}, 'yaw1': np.asarray(pl_memory_shadow_2, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['g1'], ['g1', 's1', 'yaw1'], True, True, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 17, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'g1' in pl_online_selected:
    g1 = pl_memory_shadow_0
if 's1' in pl_online_selected:
    s1 = pl_memory_shadow_1
if 'yaw1' in pl_online_selected:
    yaw1 = pl_memory_shadow_2
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 17, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'g1': np.asarray(g1, dtype=float).tolist(), 's1': {'step': s1.step, 'steps_left': s1.steps_left, 'arm': s1.arm, 'n_arms': s1.n_arms, 'holding': s1.holding, 'tip_pos': s1.tip_pos, 'tip_euler': s1.tip_euler, 'jaw_opening': s1.jaw_opening, 'object_pos': s1.object_pos, 'object_yaw': s1.object_yaw, 'grasp_point': s1.grasp_point, 'desired_goal': s1.desired_goal, 'place_point': s1.place_point}, 'yaw1': np.asarray(yaw1, dtype=float).tolist()}}, sort_keys=True))
print(pl_move(g1.tolist(), 1, arm=1, target_yaw=yaw1, step_clip=0.025, max_steps=5))
print(pl_grip(True, arm=1, steps=3))
pl_memory_before = {'g1': np.asarray(g1, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 's1': {'step': s1.step, 'steps_left': s1.steps_left, 'arm': s1.arm, 'n_arms': s1.n_arms, 'holding': s1.holding, 'tip_pos': s1.tip_pos, 'tip_euler': s1.tip_euler, 'jaw_opening': s1.jaw_opening, 'object_pos': s1.object_pos, 'object_yaw': s1.object_yaw, 'grasp_point': s1.grasp_point, 'desired_goal': s1.desired_goal, 'place_point': s1.place_point}}
pl_memory_shadow_2 = pl_observe(1)
pl_memory_shadow_0 = np.array(pl_memory_shadow_2.grasp_point)
pl_memory_shadow_1 = pl_memory_shadow_0[2] + 3 * u
pl_memory_fresh = {'g1': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 'high': np.asarray(pl_memory_shadow_1, dtype=float).tolist(), 's1': {'step': pl_memory_shadow_2.step, 'steps_left': pl_memory_shadow_2.steps_left, 'arm': pl_memory_shadow_2.arm, 'n_arms': pl_memory_shadow_2.n_arms, 'holding': pl_memory_shadow_2.holding, 'tip_pos': pl_memory_shadow_2.tip_pos, 'tip_euler': pl_memory_shadow_2.tip_euler, 'jaw_opening': pl_memory_shadow_2.jaw_opening, 'object_pos': pl_memory_shadow_2.object_pos, 'object_yaw': pl_memory_shadow_2.object_yaw, 'grasp_point': pl_memory_shadow_2.grasp_point, 'desired_goal': pl_memory_shadow_2.desired_goal, 'place_point': pl_memory_shadow_2.place_point}}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['g1'], ['g1', 'high', 's1'], True, False, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 19, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'g1' in pl_online_selected:
    g1 = pl_memory_shadow_0
if 'high' in pl_online_selected:
    high = pl_memory_shadow_1
if 's1' in pl_online_selected:
    s1 = pl_memory_shadow_2
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 19, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'g1': np.asarray(g1, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 's1': {'step': s1.step, 'steps_left': s1.steps_left, 'arm': s1.arm, 'n_arms': s1.n_arms, 'holding': s1.holding, 'tip_pos': s1.tip_pos, 'tip_euler': s1.tip_euler, 'jaw_opening': s1.jaw_opening, 'object_pos': s1.object_pos, 'object_yaw': s1.object_yaw, 'grasp_point': s1.grasp_point, 'desired_goal': s1.desired_goal, 'place_point': s1.place_point}}}, sort_keys=True))
print(pl_move([g1[0], g1[1], high], -1, arm=1, step_clip=0.025, max_steps=7))
print(pl_observe(1))