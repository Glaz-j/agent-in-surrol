pl_memory_before = {'g': np.asarray(g, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist(), 'yaw': np.asarray(yaw, dtype=float).tolist()}
pl_memory_shadow_1 = pl_observe()
pl_memory_shadow_2 = 0.01 * pl_memory_shadow_1.world_scale
pl_memory_shadow_0 = np.array(pl_memory_shadow_1.grasp_point)
pl_memory_shadow_3 = pl_memory_shadow_1.object_yaw + math.pi
pl_memory_fresh = {'g': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 's': {'step': pl_memory_shadow_1.step, 'steps_left': pl_memory_shadow_1.steps_left, 'arm': pl_memory_shadow_1.arm, 'n_arms': pl_memory_shadow_1.n_arms, 'holding': pl_memory_shadow_1.holding, 'tip_pos': pl_memory_shadow_1.tip_pos, 'tip_euler': pl_memory_shadow_1.tip_euler, 'jaw_opening': pl_memory_shadow_1.jaw_opening, 'object_pos': pl_memory_shadow_1.object_pos, 'object_yaw': pl_memory_shadow_1.object_yaw, 'grasp_point': pl_memory_shadow_1.grasp_point, 'desired_goal': pl_memory_shadow_1.desired_goal, 'place_point': pl_memory_shadow_1.place_point}, 'u': np.asarray(pl_memory_shadow_2, dtype=float).tolist(), 'yaw': np.asarray(pl_memory_shadow_3, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['g'], ['g', 's', 'u', 'yaw'], True, True, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 9, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'g' in pl_online_selected:
    g = pl_memory_shadow_0
if 's' in pl_online_selected:
    s = pl_memory_shadow_1
if 'u' in pl_online_selected:
    u = pl_memory_shadow_2
if 'yaw' in pl_online_selected:
    yaw = pl_memory_shadow_3
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 9, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'g': np.asarray(g, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist(), 'yaw': np.asarray(yaw, dtype=float).tolist()}}, sort_keys=True))
print(pl_move(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.3 * u, max_steps=10))
print(pl_grip(True, steps=4))
pl_memory_before = {'g': np.asarray(g, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist()}
pl_memory_shadow_2 = pl_observe()
pl_memory_shadow_3 = 0.01 * pl_memory_shadow_2.world_scale
pl_memory_shadow_0 = np.array(pl_memory_shadow_2.grasp_point)
pl_memory_shadow_1 = pl_memory_shadow_0[2] + 3.5 * pl_memory_shadow_3
pl_memory_fresh = {'g': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 'high': np.asarray(pl_memory_shadow_1, dtype=float).tolist(), 's': {'step': pl_memory_shadow_2.step, 'steps_left': pl_memory_shadow_2.steps_left, 'arm': pl_memory_shadow_2.arm, 'n_arms': pl_memory_shadow_2.n_arms, 'holding': pl_memory_shadow_2.holding, 'tip_pos': pl_memory_shadow_2.tip_pos, 'tip_euler': pl_memory_shadow_2.tip_euler, 'jaw_opening': pl_memory_shadow_2.jaw_opening, 'object_pos': pl_memory_shadow_2.object_pos, 'object_yaw': pl_memory_shadow_2.object_yaw, 'grasp_point': pl_memory_shadow_2.grasp_point, 'desired_goal': pl_memory_shadow_2.desired_goal, 'place_point': pl_memory_shadow_2.place_point}, 'u': np.asarray(pl_memory_shadow_3, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['g'], ['g', 'high', 's', 'u'], True, False, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 11, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'g' in pl_online_selected:
    g = pl_memory_shadow_0
if 'high' in pl_online_selected:
    high = pl_memory_shadow_1
if 's' in pl_online_selected:
    s = pl_memory_shadow_2
if 'u' in pl_online_selected:
    u = pl_memory_shadow_3
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 11, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'g': np.asarray(g, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([g[0], g[1], high], gripper=-1, max_steps=10))
print(pl_observe())