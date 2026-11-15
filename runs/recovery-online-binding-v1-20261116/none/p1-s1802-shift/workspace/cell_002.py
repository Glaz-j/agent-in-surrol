s = pl_observe()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('Plan: hover and align ~10 steps; descend ~9; close 4; lift ~9; transport ~6; release 6. high=', high)
pl_memory_before = {'g': np.asarray(g, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist(), 'yaw': np.asarray(yaw, dtype=float).tolist()}
pl_memory_shadow_1 = pl_observe()
pl_memory_shadow_2 = 0.01 * pl_memory_shadow_1.world_scale
pl_memory_shadow_0 = np.array(pl_memory_shadow_1.grasp_point)
pl_memory_shadow_3 = pl_memory_shadow_1.object_yaw + math.pi
pl_memory_fresh = {'g': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 's': {'step': pl_memory_shadow_1.step, 'steps_left': pl_memory_shadow_1.steps_left, 'arm': pl_memory_shadow_1.arm, 'n_arms': pl_memory_shadow_1.n_arms, 'holding': pl_memory_shadow_1.holding, 'tip_pos': pl_memory_shadow_1.tip_pos, 'tip_euler': pl_memory_shadow_1.tip_euler, 'jaw_opening': pl_memory_shadow_1.jaw_opening, 'object_pos': pl_memory_shadow_1.object_pos, 'object_yaw': pl_memory_shadow_1.object_yaw, 'grasp_point': pl_memory_shadow_1.grasp_point, 'desired_goal': pl_memory_shadow_1.desired_goal, 'place_point': pl_memory_shadow_1.place_point}, 'u': np.asarray(pl_memory_shadow_2, dtype=float).tolist(), 'yaw': np.asarray(pl_memory_shadow_3, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['g'], ['g', 's', 'u', 'yaw'], True, True, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 8, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'g' in pl_online_selected:
    g = pl_memory_shadow_0
if 's' in pl_online_selected:
    s = pl_memory_shadow_1
if 'u' in pl_online_selected:
    u = pl_memory_shadow_2
if 'yaw' in pl_online_selected:
    yaw = pl_memory_shadow_3
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 8, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'g': np.asarray(g, dtype=float).tolist(), 's': {'step': s.step, 'steps_left': s.steps_left, 'arm': s.arm, 'n_arms': s.n_arms, 'holding': s.holding, 'tip_pos': s.tip_pos, 'tip_euler': s.tip_euler, 'jaw_opening': s.jaw_opening, 'object_pos': s.object_pos, 'object_yaw': s.object_yaw, 'grasp_point': s.grasp_point, 'desired_goal': s.desired_goal, 'place_point': s.place_point}, 'u': np.asarray(u, dtype=float).tolist(), 'yaw': np.asarray(yaw, dtype=float).tolist()}}, sort_keys=True))
print(pl_move([g[0], g[1], g[2] + 2.5 * u], gripper=1, target_yaw=yaw, step_clip=0.8 * u, max_steps=13))