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
    return bool(bool(result is not None and target is not None and (not result.reached) and (state.arm == arm) and (not state.terminated) and (not state.truncated) and (not result.terminated) and (not result.truncated) and (budget > 0)))

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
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
    operations = []
    geometry_selected = False
    if context.get('remaining_fraction', 0) <= 0 or context.get('updates_left', 0) <= 0:
        operations = ['keep' for b in bindings]
    else:
        for b in bindings:
            operation = 'keep'
            holding_known = bool(b.get('fresh_holding', []))
            held = any([h for h in b.get('fresh_holding', [])])
            spatial_source = b.get('direct_field') in ('grasp_point', 'object_pos') or any([f in ('grasp_point', 'object_pos') for f in b.get('origin_fields', [])])
            lateral_use = any([r in ('target_vector', 'target0_vector', 'target1_vector', 'target_x', 'target0_x', 'target1_x', 'target_y', 'target0_y', 'target1_y') for r in b.get('current_roles', [])])
            vertical_use = any([r in ('target_vector', 'target0_vector', 'target1_vector', 'target_z', 'target0_z', 'target1_z') for r in b.get('current_roles', [])])
            delta = b.get('scaled_delta', [])
            if context.get('single_arm_motion', False) and holding_known and spatial_source:
                if not held:
                    threshold = 0.01 if context.get('open_command', False) else 0.001
                    if b.get('kind') == 'vector3' and len(delta) == 3:
                        repair_xy = lateral_use and max(abs(delta[0]), abs(delta[1])) > threshold
                        repair_z = vertical_use and abs(delta[2]) > threshold
                        if repair_xy and repair_z:
                            operation = 'refresh'
                        elif repair_xy:
                            operation = 'refresh_xy'
                        elif repair_z:
                            operation = 'refresh_z'
                    elif b.get('kind') == 'scalar' and len(delta) == 1 and (lateral_use or vertical_use) and (abs(delta[0]) > threshold):
                        operation = 'refresh'
                elif not context.get('open_command', False) and (not b.get('direct_field')) and vertical_use:
                    if b.get('kind') == 'vector3' and len(delta) == 3:
                        if delta[2] > 0.01 and delta[2] > 4 * max(abs(delta[0]), abs(delta[1])):
                            operation = 'refresh_z'
                    elif b.get('kind') == 'scalar' and len(delta) == 1:
                        if 2 in b.get('coordinate_reads', []) and delta[0] > 0.01:
                            operation = 'refresh'
            if operation != 'keep':
                geometry_selected = True
            operations.append(operation)
        if geometry_selected:
            for i, b in enumerate(bindings):
                unheld = bool(b.get('fresh_holding', [])) and (not any([h for h in b.get('fresh_holding', [])]))
                yaw_source = b.get('direct_field') == 'object_yaw' or 'object_yaw' in b.get('origin_fields', [])
                if unheld and b.get('kind') == 'scalar' and yaw_source and ('argument_target_yaw' in b.get('current_roles', [])) and (b.get('scaled_delta_norm', 0) > 0):
                    operations[i] = 'refresh'
    return operations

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