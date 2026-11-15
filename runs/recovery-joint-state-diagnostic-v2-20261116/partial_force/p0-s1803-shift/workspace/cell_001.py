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

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    index = pl_counter[0] - 1
    if index == 1:
        decision = True
        policy = 'probe'
    elif index < 1:
        decision = bool(bool(result is not None and target is not None and (not result.reached) and (state.arm == arm) and (not state.terminated) and (not state.truncated) and (not result.terminated) and (not result.truncated) and (budget > 0)))
        policy = 'simple'
    else:
        decision = bool(bool(result is not None and target is not None and (not result.reached) and (state.arm == arm) and (not state.terminated) and (not state.truncated) and (not result.terminated) and (not result.truncated) and (budget > 0)))
        policy = 'simple'
    features = {'reached': bool(result.reached), 'closed_jaw': bool(gripper < 0), 'fresh_holding': bool(state.holding), 'cached_holding': bool(previous.holding), 'remaining_fraction': budget / 50.0, 'two_arm_fraction': state.n_arms / 2.0, 'fraction_cap_used': result.steps_used / max(1, cap), 'residual_in_action_units': result.final_dist / max(1e-06, 0.01 * state.world_scale), 'tip_to_grasp_in_action_units': float(np.linalg.norm(np.array(state.tip_pos) - np.array(state.grasp_point))) / max(1e-06, 0.01 * state.world_scale), 'cached_age_fraction': max(0, previous.steps_left - budget) / 50.0, 'repair_invocations_fraction': pl_repair_count[0] / 2.0}
    print('REFRESH_RECOVERY_SITE ' + json.dumps({'checkpoint': index, 'step': state.step, 'arm': arm, 'budget': budget, 'repair_invocations_before': pl_repair_count[0], 'features': features, 'selected_for_probe': bool(index == 1), 'policy': policy, 'decision': bool(decision)}, sort_keys=True))
    return bool(decision)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    pl_refresh_index = pl_counter[0] - 1
    if pl_refresh_index == 1:
        print('REFRESH_RECOVERY_BODY ' + json.dumps({'checkpoint': pl_refresh_index, 'policy': 'probe', 'body_sha256': '6cc13197f78dd62ae1123996c89c3df43a332b6f2a69dc1ca39d6a46ff9df4a7'}, sort_keys=True))
        if result is None or target is None or result.reached or result.terminated or result.truncated:
            return result
        if state.terminated or state.truncated or state.arm != arm or (budget < 1):
            return result
        steps = min(6, int(budget))
        result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=steps)
        return result
    if pl_refresh_index < 1:
        print('REFRESH_RECOVERY_BODY ' + json.dumps({'checkpoint': pl_refresh_index, 'policy': 'simple', 'body_sha256': '6cc13197f78dd62ae1123996c89c3df43a332b6f2a69dc1ca39d6a46ff9df4a7'}, sort_keys=True))
        if result is None or target is None or result.reached or result.terminated or result.truncated:
            return result
        if state.terminated or state.truncated or state.arm != arm or (budget < 1):
            return result
        steps = min(6, int(budget))
        result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=steps)
        return result
    if True:
        print('REFRESH_RECOVERY_BODY ' + json.dumps({'checkpoint': pl_refresh_index, 'policy': 'simple', 'body_sha256': '6cc13197f78dd62ae1123996c89c3df43a332b6f2a69dc1ca39d6a46ff9df4a7'}, sort_keys=True))
        if result is None or target is None or result.reached or result.terminated or result.truncated:
            return result
        if state.terminated or state.truncated or state.arm != arm or (budget < 1):
            return result
        steps = min(6, int(budget))
        result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=steps)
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
        fired = pl_monitor(state, previous, result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps, budget)
        if fired and (not state.terminated) and (not state.truncated) and (budget > 0) and (pl_repair_count[0] < 2):
            pl_repair_count[0] += 1
            before_repair_step = state.step
            result = pl_repair(state, previous, result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps, budget)
            after_repair = pl_observe(arm)
            repair_steps = after_repair.step - before_repair_step
            repaired = True
    event = {'index': index, 'step': checkpoint_step, 'features': features, 'score': float(score), 'check': check, 'allowed': bool(allowed), 'fired': bool(fired), 'repaired': repaired, 'repair_steps': repair_steps, 'cache_miss': cache_miss}
    print('MONITOR_EVENT ' + json.dumps(event, sort_keys=True))
    return result