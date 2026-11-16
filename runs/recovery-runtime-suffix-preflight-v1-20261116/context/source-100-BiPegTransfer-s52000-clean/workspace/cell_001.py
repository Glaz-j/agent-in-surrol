import json
pl_clock = [0]
pl_cache = [None for i in range(robo.n_arms)]
pl_cache_clock = [0 for i in range(robo.n_arms)]
pl_counter = [0]
pl_repair_count = [0]
pl_mode = 'always'
pl_probe = -1
pl_coefficients = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
pl_threshold = 0.0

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

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget, continuation):
    return bool((result is not None and target is not None and (state.arm == arm) and (not state.terminated) and (not state.truncated) and (not result.terminated) and (not result.truncated) and (budget > 0)) and (not result.reached or (gripper < 0 and (not state.holding) and (budget >= 10) and (float(target[2]) - float(state.grasp_point[2]) > 0.008 * state.world_scale))))

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget, continuation):
    if result is None or target is None or result.terminated or result.truncated or state.terminated or state.truncated or (state.arm != arm) or (budget < 1):
        return result
    missing = gripper < 0 and (not state.holding) and (budget >= 10) and (float(target[2]) - float(state.grasp_point[2]) > 0.008 * state.world_scale)
    if missing:
        stop = state.step + min(14, int(budget) - 4)
        grasp = np.array(state.grasp_point, dtype=float)
        approach = grasp + np.array([0.0, 0.0, 0.006 * state.world_scale])
        repair_speed = min(0.01 * state.world_scale, max(float(speed) if speed is not None else 0.0, 0.01 * state.world_scale))
        result = robo.move_to(approach, gripper=1, arm=arm, target_yaw=state.object_yaw, target_pitch=pitch, tol=tol, step_clip=repair_speed, max_steps=min(4, stop - state.step))
        current = robo.state(arm=arm)
        if current.terminated or current.truncated or stop - current.step < 4:
            return result
        grasp = np.array(current.grasp_point, dtype=float)
        result = robo.move_to(grasp, gripper=1, arm=arm, target_yaw=current.object_yaw, target_pitch=pitch, tol=0.0005 * state.world_scale, step_clip=repair_speed, max_steps=min(3, stop - current.step - 3))
        current = robo.state(arm=arm)
        if current.terminated or current.truncated or stop - current.step < 3 or (not result.reached):
            return result
        robo.set_gripper(True, arm=arm, steps=2)
        current = robo.state(arm=arm)
        if current.terminated or current.truncated or stop - current.step < 1:
            return result
        result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=repair_speed, max_steps=min(6, stop - current.step))
    elif not result.reached:
        result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=min(6, int(budget)))
    return result

def pl_move(xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None, tol=None, step_clip=None, max_steps=40, continuation=None):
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
    features = [float(result.reached), min(2.0, result.steps_used / max(1, max_steps)), min(10.0, result.final_dist / max(1e-06, 0.01 * robo.world_scale)), float(gripper < 0), float(previous.holding), min(1.0, age / 50.0), min(1.0, remaining / 50.0), robo.n_arms / 2.0]
    score = pl_coefficients[0]
    for i in range(len(features)):
        score += pl_coefficients[i + 1] * features[i]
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
    allowed = not result.terminated and (not result.truncated) and (remaining > 0)
    check = bool(check and allowed)
    fired = False
    repaired = False
    repair_steps = 0
    if check:
        state = pl_observe(arm)
        budget = state.steps_left
        fired = pl_monitor(state, previous, result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps, budget, continuation)
        if fired and (not state.terminated) and (not state.truncated) and (budget > 0) and (pl_repair_count[0] < 2):
            pl_repair_count[0] += 1
            before_repair_step = state.step
            result = pl_repair(state, previous, result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps, budget, continuation)
            after_repair = pl_observe(arm)
            repair_steps = after_repair.step - before_repair_step
            repaired = True
    event = {'index': index, 'step': checkpoint_step, 'features': features, 'score': float(score), 'check': check, 'allowed': bool(allowed), 'fired': bool(fired), 'repaired': repaired, 'repair_steps': repair_steps, 'cache_miss': cache_miss, 'continuation': continuation}
    print('MONITOR_EVENT ' + json.dumps(event, sort_keys=True))
    return result