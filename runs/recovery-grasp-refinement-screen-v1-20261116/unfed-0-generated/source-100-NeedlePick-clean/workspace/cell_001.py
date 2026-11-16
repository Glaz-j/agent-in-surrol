import math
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
    return bool(result is not None and target is not None and (state.arm == arm) and (not state.terminated) and (not state.truncated) and (not result.terminated) and (not result.truncated) and (state.world_scale > 0) and (state.n_arms in (1, 2)) and (gripper < 0) and (not state.holding) and (min(budget, state.steps_left) >= 18) and (float(target[2]) - float(state.grasp_point[2]) > 0.008 * state.world_scale))

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    if result is None or target is None or state.arm != arm or state.terminated or state.truncated or result.terminated or result.truncated:
        return result
    if gripper >= 0 or state.holding or state.n_arms not in (1, 2) or (min(int(budget), int(state.steps_left)) < 18):
        return result
    scale = float(state.world_scale)
    if not math.isfinite(scale) or scale <= 0:
        return result
    destination = np.array(target, dtype=float)
    grasp = np.array(state.grasp_point, dtype=float)
    if not np.all(np.isfinite(destination)) or not np.all(np.isfinite(grasp)) or destination[2] - grasp[2] <= 0.008 * scale:
        return result
    reserve = 8 if state.n_arms == 2 else 6
    limit = min(14, min(int(budget), int(state.steps_left)) - reserve)
    left = limit
    start_step = int(state.step)
    current = state
    velocity = 0.01 * scale
    epsilon = 0.0002 * scale
    if tol is not None and math.isfinite(float(tol)) and (float(tol) > 0):
        epsilon = min(float(tol), 0.0005 * scale)
    if state.n_arms == 2:
        other = robo.state(arm=1 - int(arm))
        if other.terminated or other.truncated or other.steps_left <= reserve or other.holding:
            return result
        current = robo.state(arm=arm)
        if current.terminated or current.truncated or current.steps_left <= reserve or current.holding:
            return result
        grasp = np.array(current.grasp_point, dtype=float)
        if not np.all(np.isfinite(grasp)) or destination[2] - grasp[2] <= 0.008 * scale:
            return result
    left = min(left, limit - max(0, int(current.step) - start_step), int(current.steps_left) - reserve)
    approach = grasp + np.array([0.0, 0.0, 0.004 * scale])
    probe = approach.copy()
    transport_need = max(1, int(math.ceil(max(0.0, float(np.linalg.norm(destination - probe)) - epsilon) / velocity)))
    approach_need = max(1, int(math.ceil(max(0.0, float(np.linalg.norm(approach - np.array(current.tip_pos))) - epsilon) / velocity)))
    if approach_need > 4 or approach_need + transport_need + 6 > left:
        return result
    allowance = min(4, left - transport_need - 5)
    if allowance < approach_need:
        return result
    result = robo.move_to(approach.tolist(), gripper=1, arm=arm, target_yaw=current.object_yaw, target_pitch=pitch, tol=epsilon, step_clip=velocity, max_steps=int(allowance))
    left -= int(result.steps_used)
    if result.terminated or result.truncated:
        return result
    current = robo.state(arm=arm)
    left = min(left, limit - max(0, int(current.step) - start_step), int(current.steps_left) - reserve)
    if current.terminated or current.truncated or left < transport_need + 4 or (not result.reached) or (not result.angle_reached) or current.holding:
        return result
    grasp = np.array(current.grasp_point, dtype=float)
    contact_need = max(1, int(math.ceil(max(0.0, float(np.linalg.norm(grasp - np.array(current.tip_pos))) - epsilon) / velocity)))
    allowance = min(3, left - transport_need - 3)
    if allowance < contact_need:
        return result
    result = robo.move_to(grasp.tolist(), gripper=1, arm=arm, target_yaw=current.object_yaw, target_pitch=pitch, tol=epsilon, step_clip=velocity, max_steps=int(allowance))
    left -= int(result.steps_used)
    if result.terminated or result.truncated:
        return result
    current = robo.state(arm=arm)
    left = min(left, limit - max(0, int(current.step) - start_step), int(current.steps_left) - reserve)
    if current.terminated or current.truncated or left < transport_need + 3 or (not result.reached) or (not result.angle_reached):
        return result
    if float(np.linalg.norm(np.array(current.tip_pos) - np.array(current.grasp_point))) > 0.0015 * scale:
        return result
    closure = robo.set_gripper(close=True, arm=arm, steps=2)
    left -= int(closure.steps_used)
    if closure.terminated or closure.truncated:
        return result
    current = robo.state(arm=arm)
    left = min(left, limit - max(0, int(current.step) - start_step), int(current.steps_left) - reserve)
    if current.terminated or current.truncated or left < transport_need + 1:
        return result
    if not current.holding and float(np.linalg.norm(np.array(current.tip_pos) - np.array(current.grasp_point))) > 0.0015 * scale:
        return result
    probe = np.array(current.tip_pos, dtype=float) + np.array([0.0, 0.0, 0.004 * scale])
    allowance = min(2, left - transport_need)
    if allowance < 1:
        return result
    result = robo.move_to(probe.tolist(), gripper=-1, arm=arm, target_yaw=current.object_yaw, target_pitch=pitch, tol=epsilon, step_clip=velocity, max_steps=int(allowance))
    left -= int(result.steps_used)
    if result.terminated or result.truncated:
        return result
    current = robo.state(arm=arm)
    left = min(left, limit - max(0, int(current.step) - start_step), int(current.steps_left) - reserve)
    if current.terminated or current.truncated or (not current.holding) or (not result.reached) or (left < 1):
        return result
    transport_need = max(1, int(math.ceil(max(0.0, float(np.linalg.norm(destination - np.array(current.tip_pos))) - epsilon) / velocity)))
    if transport_need > left:
        return result
    result = robo.move_to(destination.tolist(), gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=velocity, max_steps=int(left))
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
pl_online_used = 0

def pl_online_decide(before, fresh, direct, roots, single, open_command, step, scale, used, spec):
    payload = pl_binding_features(spec, before, fresh, step=step, horizon=50, scale=scale, used=used)
    unchanged = json.dumps(payload, sort_keys=True)
    operations = pl_binding_policy(payload['bindings'], payload['context'])
    if json.dumps(payload, sort_keys=True) != unchanged:
        raise ValueError('binding policy changed its inputs')
    if not isinstance(operations, list) or len(operations) != len(spec['private_roots']):
        raise ValueError('one operation per source binding required')
    for operation, binding in zip(operations, payload['bindings']):
        if operation not in ('keep', 'refresh', 'refresh_xy', 'refresh_z'):
            raise ValueError('unknown binding operation')
        if operation in ('refresh_xy', 'refresh_z') and binding['kind'] != 'vector3':
            raise ValueError('coordinate edit requires a vector')
    if (used >= 1 or step >= 50) and any([operation != 'keep' for operation in operations]):
        raise ValueError('binding update budget exceeded')
    by_name = dict(zip(spec['private_roots'], operations))
    selected = sorted([name for name in roots if by_name[name] != 'keep'])
    return (selected, bool(selected), operations, by_name)

def pl_binding_features(spec, before, fresh, *, step, horizon, scale, used=0):
    if set(before) != set(spec['private_roots']) or set(fresh) != set(before):
        raise ValueError('binding snapshot coverage differs')
    if not (isinstance(scale, (int, float)) and (not isinstance(scale, bool)) and math.isfinite(scale) and (scale > 0) and isinstance(step, int) and (not isinstance(step, bool)) and (0 <= step <= horizon) and isinstance(horizon, int) and (not isinstance(horizon, bool)) and (horizon > 0) and isinstance(used, int) and (not isinstance(used, bool)) and (used >= 0)):
        raise ValueError('invalid public time, scale or update count')
    rows = []
    for name, meta in zip(spec['private_roots'], spec['descriptors']):
        a, b = (before[name], fresh[name])
        state = meta['observation_object']
        vector = isinstance(a, list) and isinstance(b, list) and (len(a) == len(b) == 3)
        scalar = isinstance(a, (int, float)) and isinstance(b, (int, float)) and (not isinstance(a, bool)) and (not isinstance(b, bool))
        if state:
            if not isinstance(a, dict) or not isinstance(b, dict):
                raise ValueError('observation snapshot required')
            kind = 'observation'
            delta = []
        elif vector:
            if not all([isinstance(v, (int, float)) and (not isinstance(v, bool)) and math.isfinite(v) for v in a + b]):
                raise ValueError('finite vector required')
            kind = 'vector3'
            delta = [(y - x) / scale for x, y in zip(a, b)]
        elif scalar:
            if not math.isfinite(a) or not math.isfinite(b):
                raise ValueError('finite scalar required')
            kind = 'scalar'
            delta = [(b - a) / scale]
        else:
            raise ValueError('unsupported binding value shape')
        observed = [spec['private_roots'][i] for i in meta['observation_dependencies']]
        rows.append({**meta, 'kind': kind, 'scaled_delta': delta, 'scaled_delta_norm': math.sqrt(sum([v * v for v in delta])), 'fresh_holding': [bool(fresh[n]['holding']) for n in observed], 'observation_age_fractions': [max(0, step - before[n]['step']) / horizon for n in observed]})
    return {'bindings': rows, 'context': {'remaining_fraction': max(0, horizon - step) / horizon, 'updates_left': max(0, 1 - used), 'single_arm_motion': spec['single_arm_motion'], 'open_command': spec['open_command']}}

def pl_binding_policy(bindings, context):
    ops = ['keep' for binding in bindings]
    if context['updates_left'] == 0 or context['remaining_fraction'] == 0 or (not context['single_arm_motion']):
        return ops
    chosen = []
    distance = 0.0
    for index, binding in enumerate(bindings):
        if binding['kind'] == 'vector3' and binding['direct_field'] in ('grasp_point', 'object_pos', 'tip_pos', 'place_point', 'desired_goal'):
            chosen.append(index)
            distance = max(distance, binding['scaled_delta_norm'])
    if chosen and len(chosen) < len(bindings) and (distance >= 0.001):
        for index, binding in enumerate(bindings):
            if index in chosen:
                ops[index] = 'refresh_xy'
    return ops

def pl_binding_commit(old, fresh, operation):
    if operation == 'refresh':
        return fresh
    if operation not in ('refresh_xy', 'refresh_z'):
        raise ValueError('unsupported committed binding operation')
    if isinstance(old, np.ndarray):
        if np.asarray(old).shape != (3,):
            raise ValueError('three-vector array required')
        changed = np.array(old, copy=True)
    elif isinstance(old, (list, tuple)) and len(old) == 3:
        changed = list(old)
    else:
        raise ValueError('unsupported coordinate container')
    for coordinate in (0, 1) if operation == 'refresh_xy' else (2,):
        changed[coordinate] = fresh[coordinate]
    return tuple(changed) if isinstance(old, tuple) else changed