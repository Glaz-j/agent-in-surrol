live = pl_observe(0)
grab0 = np.array(live.grasp_point)
pl_memory_before = {'grab0': np.asarray(grab0, dtype=float).tolist(), 'live': {'step': live.step, 'steps_left': live.steps_left, 'arm': live.arm, 'n_arms': live.n_arms, 'holding': live.holding, 'tip_pos': live.tip_pos, 'tip_euler': live.tip_euler, 'jaw_opening': live.jaw_opening, 'object_pos': live.object_pos, 'object_yaw': live.object_yaw, 'grasp_point': live.grasp_point, 'desired_goal': live.desired_goal, 'place_point': live.place_point}}
pl_memory_shadow_1 = pl_observe(0)
pl_memory_shadow_0 = np.array(pl_memory_shadow_1.grasp_point)
pl_memory_fresh = {'grab0': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 'live': {'step': pl_memory_shadow_1.step, 'steps_left': pl_memory_shadow_1.steps_left, 'arm': pl_memory_shadow_1.arm, 'n_arms': pl_memory_shadow_1.n_arms, 'holding': pl_memory_shadow_1.holding, 'tip_pos': pl_memory_shadow_1.tip_pos, 'tip_euler': pl_memory_shadow_1.tip_euler, 'jaw_opening': pl_memory_shadow_1.jaw_opening, 'object_pos': pl_memory_shadow_1.object_pos, 'object_yaw': pl_memory_shadow_1.object_yaw, 'grasp_point': pl_memory_shadow_1.grasp_point, 'desired_goal': pl_memory_shadow_1.desired_goal, 'place_point': pl_memory_shadow_1.place_point}}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['grab0'], ['grab0', 'live'], True, True, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 26, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'grab0' in pl_online_selected:
    grab0 = pl_memory_shadow_0
if 'live' in pl_online_selected:
    live = pl_memory_shadow_1
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 26, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'grab0': np.asarray(grab0, dtype=float).tolist(), 'live': {'step': live.step, 'steps_left': live.steps_left, 'arm': live.arm, 'n_arms': live.n_arms, 'holding': live.holding, 'tip_pos': live.tip_pos, 'tip_euler': live.tip_euler, 'jaw_opening': live.jaw_opening, 'object_pos': live.object_pos, 'object_yaw': live.object_yaw, 'grasp_point': live.grasp_point, 'desired_goal': live.desired_goal, 'place_point': live.place_point}}}, sort_keys=True))
print(pl_move([grab0[0], grab0[1], 3.725], 1, arm=0, target_yaw=live.object_yaw + math.pi, step_clip=0.05, max_steps=3))
pl_memory_before = {'grab0': np.asarray(grab0, dtype=float).tolist(), 'live': {'step': live.step, 'steps_left': live.steps_left, 'arm': live.arm, 'n_arms': live.n_arms, 'holding': live.holding, 'tip_pos': live.tip_pos, 'tip_euler': live.tip_euler, 'jaw_opening': live.jaw_opening, 'object_pos': live.object_pos, 'object_yaw': live.object_yaw, 'grasp_point': live.grasp_point, 'desired_goal': live.desired_goal, 'place_point': live.place_point}}
pl_memory_shadow_1 = pl_observe(0)
pl_memory_shadow_0 = np.array(pl_memory_shadow_1.grasp_point)
pl_memory_fresh = {'grab0': np.asarray(pl_memory_shadow_0, dtype=float).tolist(), 'live': {'step': pl_memory_shadow_1.step, 'steps_left': pl_memory_shadow_1.steps_left, 'arm': pl_memory_shadow_1.arm, 'n_arms': pl_memory_shadow_1.n_arms, 'holding': pl_memory_shadow_1.holding, 'tip_pos': pl_memory_shadow_1.tip_pos, 'tip_euler': pl_memory_shadow_1.tip_euler, 'jaw_opening': pl_memory_shadow_1.jaw_opening, 'object_pos': pl_memory_shadow_1.object_pos, 'object_yaw': pl_memory_shadow_1.object_yaw, 'grasp_point': pl_memory_shadow_1.grasp_point, 'desired_goal': pl_memory_shadow_1.desired_goal, 'place_point': pl_memory_shadow_1.place_point}}
pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide(pl_memory_before, pl_memory_fresh, ['grab0'], ['grab0', 'live'], True, True, pl_clock[0], robo.world_scale, pl_online_used)
print('ONLINE_BINDING_SITE ' + json.dumps({'statement': 27, 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, 'distance_m': pl_online_distance}, sort_keys=True))
pl_online_used += int(pl_online_trigger)
if 'grab0' in pl_online_selected:
    grab0 = pl_memory_shadow_0
if 'live' in pl_online_selected:
    live = pl_memory_shadow_1
print('MEMORY_PATCH_EVENT ' + json.dumps({'statement': 27, 'selected_roots': pl_online_selected, 'before': pl_memory_before, 'fresh': pl_memory_fresh, 'after': {'grab0': np.asarray(grab0, dtype=float).tolist(), 'live': {'step': live.step, 'steps_left': live.steps_left, 'arm': live.arm, 'n_arms': live.n_arms, 'holding': live.holding, 'tip_pos': live.tip_pos, 'tip_euler': live.tip_euler, 'jaw_opening': live.jaw_opening, 'object_pos': live.object_pos, 'object_yaw': live.object_yaw, 'grasp_point': live.grasp_point, 'desired_goal': live.desired_goal, 'place_point': live.place_point}}}, sort_keys=True))
print(pl_move(grab0.tolist(), 1, arm=0, step_clip=0.02, max_steps=3))
print(pl_grip(True, arm=0, steps=3))
print(pl_grip(False, arm=1, steps=2))
print(pl_observe(0))
print(pl_observe(1))