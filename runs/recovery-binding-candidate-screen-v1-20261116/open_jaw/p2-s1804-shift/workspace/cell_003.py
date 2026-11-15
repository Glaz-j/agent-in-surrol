u = 0.05
g0 = np.array(s0.grasp_point)
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
handoff1 = np.array([g1[0], -0.025, high])
hover0 = g0 + (handoff1 - g1)
hover0[2] = 3.725
hover1 = g1 + np.array([0, 0, 0.08])
yaw0 = s0.object_yaw + math.pi
yaw1 = s1.object_yaw
print('plan', hover0, hover1, handoff1)
pl_memory_before = {'g0': np.asarray(g0, dtype=float).tolist(), 'g1': np.asarray(g1, dtype=float).tolist(), 'handoff1': np.asarray(handoff1, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 'hover0': np.asarray(hover0, dtype=float).tolist(), 'hover1': np.asarray(hover1, dtype=float).tolist(), 's0': {'step': s0.step, 'steps_left': s0.steps_left, 'arm': s0.arm, 'n_arms': s0.n_arms, 'holding': s0.holding, 'tip_pos': s0.tip_pos, 'tip_euler': s0.tip_euler, 'jaw_opening': s0.jaw_opening, 'object_pos': s0.object_pos, 'object_yaw': s0.object_yaw, 'grasp_point': s0.grasp_point, 'desired_goal': s0.desired_goal, 'place_point': s0.place_point}, 's1': {'step': s1.step, 'steps_left': s1.steps_left, 'arm': s1.arm, 'n_arms': s1.n_arms, 'holding': s1.holding, 'tip_pos': s1.tip_pos, 'tip_euler': s1.tip_euler, 'jaw_opening': s1.jaw_opening, 'object_pos': s1.object_pos, 'object_yaw': s1.object_yaw, 'grasp_point': s1.grasp_point, 'desired_goal': s1.desired_goal, 'place_point': s1.place_point}, 'yaw0': np.asarray(yaw0, dtype=float).tolist(), 'yaw1': np.asarray(yaw1, dtype=float).tolist()}
pl_memory_shadow_6 = pl_observe(0)
pl_memory_shadow_7 = pl_observe(1)
pl_memory_shadow_0 = np.array(pl_memory_shadow_6.grasp_point)
pl_memory_shadow_1 = np.array(pl_memory_shadow_7.grasp_point)
pl_memory_shadow_3 = pl_memory_shadow_1[2] + 3 * u
pl_memory_shadow_2 = np.array([pl_memory_shadow_1[0], -0.025, pl_memory_shadow_3])
pl_memory_shadow_4 = pl_memory_shadow_0 + (pl_memory_shadow_2 - pl_memory_shadow_1)
pl_memory_shadow_4[2] = 3.725
pl_memory_shadow_5 = pl_memory_shadow_1 + np.array([0, 0, 0.08])
pl_memory_shadow_8 = pl_memory_shadow_6.object_yaw + math.pi
pl_memory_shadow_9 = pl_memory_shadow_7.object_yaw
pl_memory_fresh = {'g0': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 'g1': np.asarray(pl_memory_shadow_1, dtype=float).tolist(), 'handoff1': np.asarray(pl_memory_shadow_2, dtype=float).tolist(), 'high': np.asarray(pl_memory_shadow_3, dtype=float).tolist(), 'hover0': np.asarray(pl_memory_shadow_4, dtype=float).tolist(), 'hover1': np.asarray(pl_memory_shadow_5, dtype=float).tolist(), 's0': {'step': pl_memory_shadow_6.step, 'steps_left': pl_memory_shadow_6.steps_left, 'arm': pl_memory_shadow_6.arm, 'n_arms': pl_memory_shadow_6.n_arms, 'holding': pl_memory_shadow_6.holding, 'tip_pos': pl_memory_shadow_6.tip_pos, 'tip_euler': pl_memory_shadow_6.tip_euler, 'jaw_opening': pl_memory_shadow_6.jaw_opening, 'object_pos': pl_memory_shadow_6.object_pos, 'object_yaw': pl_memory_shadow_6.object_yaw, 'grasp_point': pl_memory_shadow_6.grasp_point, 'desired_goal': pl_memory_shadow_6.desired_goal, 'place_point': pl_memory_shadow_6.place_point}, 's1': {'step': pl_memory_shadow_7.step, 'steps_left': pl_memory_shadow_7.steps_left, 'arm': pl_memory_shadow_7.arm, 'n_arms': pl_memory_shadow_7.n_arms, 'holding': pl_memory_shadow_7.holding, 'tip_pos': pl_memory_shadow_7.tip_pos, 'tip_euler': pl_memory_shadow_7.tip_euler, 'jaw_opening': pl_memory_shadow_7.jaw_opening, 'object_pos': pl_memory_shadow_7.object_pos, 'object_yaw': pl_memory_shadow_7.object_yaw, 'grasp_point': pl_memory_shadow_7.grasp_point, 'desired_goal': pl_memory_shadow_7.desired_goal, 'place_point': pl_memory_shadow_7.place_point}, 'yaw0': np.asarray(pl_memory_shadow_8, dtype=float).tolist(), 'yaw1': np.asarray(pl_memory_shadow_9, dtype=float).tolist()}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['g0', 'g1'], ['g0', 'g1', 'handoff1', 'high', 'hover0', 'hover1', 's0', 's1', 'yaw0', 'yaw1'], False, True, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 15, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'g0' in pl_online_selected:
    g0 = pl_memory_shadow_0
if 'g1' in pl_online_selected:
    g1 = pl_memory_shadow_1
if 'handoff1' in pl_online_selected:
    handoff1 = pl_memory_shadow_2
if 'high' in pl_online_selected:
    high = pl_memory_shadow_3
if 'hover0' in pl_online_selected:
    hover0 = pl_memory_shadow_4
if 'hover1' in pl_online_selected:
    hover1 = pl_memory_shadow_5
if 's0' in pl_online_selected:
    s0 = pl_memory_shadow_6
if 's1' in pl_online_selected:
    s1 = pl_memory_shadow_7
if 'yaw0' in pl_online_selected:
    yaw0 = pl_memory_shadow_8
if 'yaw1' in pl_online_selected:
    yaw1 = pl_memory_shadow_9
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 15, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'g0': np.asarray(g0, dtype=float).tolist(), 'g1': np.asarray(g1, dtype=float).tolist(), 'handoff1': np.asarray(handoff1, dtype=float).tolist(), 'high': np.asarray(high, dtype=float).tolist(), 'hover0': np.asarray(hover0, dtype=float).tolist(), 'hover1': np.asarray(hover1, dtype=float).tolist(), 's0': {'step': s0.step, 'steps_left': s0.steps_left, 'arm': s0.arm, 'n_arms': s0.n_arms, 'holding': s0.holding, 'tip_pos': s0.tip_pos, 'tip_euler': s0.tip_euler, 'jaw_opening': s0.jaw_opening, 'object_pos': s0.object_pos, 'object_yaw': s0.object_yaw, 'grasp_point': s0.grasp_point, 'desired_goal': s0.desired_goal, 'place_point': s0.place_point}, 's1': {'step': s1.step, 'steps_left': s1.steps_left, 'arm': s1.arm, 'n_arms': s1.n_arms, 'holding': s1.holding, 'tip_pos': s1.tip_pos, 'tip_euler': s1.tip_euler, 'jaw_opening': s1.jaw_opening, 'object_pos': s1.object_pos, 'object_yaw': s1.object_yaw, 'grasp_point': s1.grasp_point, 'desired_goal': s1.desired_goal, 'place_point': s1.place_point}, 'yaw0': np.asarray(yaw0, dtype=float).tolist(), 'yaw1': np.asarray(yaw1, dtype=float).tolist()}}, sort_keys=True))
print(pl_both(hover0.tolist(), 1, hover1.tolist(), 1, target_angle0=yaw0, target_angle1=yaw1, step_clip=0.05, max_steps=9))
print(pl_observe(1))