
import json
pl_clock = [0]
pl_cache = [None for i in range(robo.n_arms)]
pl_cache_clock = [0 for i in range(robo.n_arms)]
pl_counter = [0]
pl_repair_count = [0]
pl_mode = 'learned'
pl_probe = -1
pl_coefficients = [-0.0099999736060732, -8.369506621592099e-09, -7.36544131065703e-09, -5.938202386236842e-10, -2.6200196246868845e-09, -7.679345314923903e-10, -2.586223315739255e-09, -5.992198468960888e-09, -6.257415165679373e-09]
pl_threshold = -0.05

def pl_observe(arm=0, step=-1):
    observed = robo.state(arm=arm, step=step)
    if step == -1:
        pl_clock[0] = observed.step
        pl_cache[arm] = observed
        pl_cache_clock[arm] = observed.step
    return observed

def pl_grip(close=True, *, arm=0, steps=4):
    response = robo.set_gripper(close, arm=arm, steps=steps)
    pl_clock[0] += response.steps_used
    return response

def pl_both(xyz0, gripper0, xyz1, gripper1, *, target_angle0=None, target_angle1=None, tol=None, step_clip=None, max_steps=40):
    response = robo.move_to_both(xyz0, gripper0, xyz1, gripper1, target_angle0=target_angle0, target_angle1=target_angle1, tol=tol, step_clip=step_clip, max_steps=max_steps)
    pl_clock[0] += max(response.first.steps_used, response.second.steps_used)
    return response

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(bool(not (state.terminated or state.truncated or result.terminated or result.truncated) and state.arm == arm and gripper < 0 and state.holding and min(budget,state.steps_left) >= 8 and (result.reached or (np.linalg.norm(np.asarray(result.start_xyz)-np.asarray(target))-np.linalg.norm(np.asarray(state.tip_pos)-np.asarray(target))) > 0.0005*state.world_scale*max(1,result.steps_used)) and ((state.place_point is not None and np.linalg.norm(np.asarray(state.place_point)[:2]-np.asarray(state.desired_goal)[:2]) > 0.0002*state.world_scale and np.linalg.norm(np.asarray(target)[:2]-np.asarray(state.place_point)[:2]) <= 0.005*state.world_scale and target[2] > state.place_point[2]+0.005*state.world_scale and max(0.001*state.world_scale,2*(tol if tol is not None else 0.0002*state.world_scale)) < np.linalg.norm(np.asarray(state.desired_goal)[:2]-np.asarray(state.achieved_goal)[:2]) <= min(5,int(min(budget,state.steps_left))-7)*0.002*state.world_scale) or ((state.place_point is None or np.linalg.norm(np.asarray(state.place_point)[:2]-np.asarray(state.desired_goal)[:2]) <= 0.0002*state.world_scale) and np.linalg.norm(np.asarray(target)-np.asarray(state.desired_goal)) <= 0.005*state.world_scale and max(0.001*state.world_scale,2*(tol if tol is not None else 0.0002*state.world_scale)) < np.linalg.norm(np.asarray(state.desired_goal)-np.asarray(state.achieved_goal)) <= min(5,int(min(budget,state.steps_left))-7)*0.002*state.world_scale))))

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    remaining = int(min(budget, state.steps_left))
    steps = min(5, remaining - 7)
    if steps < 1 or state.terminated or state.truncated or result.terminated or result.truncated or not state.holding or gripper >= 0:
        return result
    fixture = state.place_point is not None and np.linalg.norm(np.asarray(state.place_point)[:2] - np.asarray(state.desired_goal)[:2]) > 0.0002 * state.world_scale
    correction = np.asarray(state.desired_goal, dtype=float) - np.asarray(state.achieved_goal, dtype=float)
    endpoint = np.asarray(state.tip_pos, dtype=float) + correction
    if fixture:
        endpoint[2] = target[2]
    result = robo.move_to(endpoint.tolist(), gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=0.004*state.world_scale, max_steps=steps)
    return result

def pl_move(xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None, tol=None, step_clip=None, max_steps=40):
    result = robo.move_to(xyz, gripper, arm=arm, target_yaw=target_yaw, target_pitch=target_pitch, tol=tol, step_clip=step_clip, max_steps=max_steps)
    pl_clock[0] += result.steps_used
    index = pl_counter[0]
    pl_counter[0] += 1
    cache_miss = pl_cache[arm] is None
    if cache_miss:
        pl_observe(arm)
    previous = pl_cache[arm]
    checkpoint_step = pl_clock[0]
    age = max(0, pl_clock[0] - pl_cache_clock[arm])
    remaining = max(0, previous.steps_left - age)
    features = [float(result.reached), min(2.0, result.steps_used / max(1, max_steps)), min(10.0, result.final_dist / max(0.000001, 0.01 * robo.world_scale)), float(gripper < 0), float(previous.holding), min(1.0, age / 50.0), min(1.0, remaining / 50.0), robo.n_arms / 2.0]
    score = pl_coefficients[0]
    for i in range(len(features)):
        score += pl_coefficients[i+1] * features[i]
    check = False
    if pl_mode == 'always':
        check = True
    elif pl_mode == 'probe':
        check = index == pl_probe
    elif pl_mode == 'threshold':
        check = not result.reached
    elif pl_mode == 'periodic':
        check = index % 2 == 0
    elif pl_mode == 'learned':
        check = score > pl_threshold
    allowed = not result.terminated and not result.truncated and remaining > 0
    check = bool(check and allowed)
    fired = False
    repaired = False
    repair_steps = 0
    if check:
        state = pl_observe(arm)
        budget = state.steps_left
        fired = pl_monitor(state, previous, result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps, budget)
        if fired and not state.terminated and not state.truncated and budget > 0 and pl_repair_count[0] < 2:
            pl_repair_count[0] += 1
            before_repair_step = state.step
            result = pl_repair(state, previous, result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps, budget)
            after_repair = pl_observe(arm)
            repair_steps = after_repair.step - before_repair_step
            repaired = True
    event = {'index':index, 'step':checkpoint_step, 'features':features, 'score':float(score), 'check':check, 'allowed':bool(allowed), 'fired':bool(fired), 'repaired':repaired, 'repair_steps':repair_steps, 'cache_miss':cache_miss}
    print('MONITOR_EVENT ' + json.dumps(event, sort_keys=True))
    return result
