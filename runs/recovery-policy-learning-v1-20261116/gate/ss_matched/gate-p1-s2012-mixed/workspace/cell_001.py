import json
pl_clock = [0]
pl_cache = [None for i in range(robo.n_arms)]
pl_cache_clock = [0 for i in range(robo.n_arms)]
pl_counter = [0]
pl_repair_count = [0]
pl_mode = 'never'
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
    ev_arm[0] = arm
    ev_action[0] = 'grip'
    ev_terminal[0] = bool(response.terminated or response.truncated)
    if ev_last[arm] is not None:
        ev_last[arm][2] = -1 if close else 1
    return response

def pl_both(xyz0, gripper0, xyz1, gripper1, *, target_angle0=None, target_angle1=None, tol=None, step_clip=None, max_steps=40):
    response = robo.move_to_both(xyz0, gripper0, xyz1, gripper1, target_angle0=target_angle0, target_angle1=target_angle1, tol=tol, step_clip=step_clip, max_steps=max_steps)
    pl_clock[0] += max(response.first.steps_used, response.second.steps_used)
    ev_action[0] = 'both'
    ev_terminal[0] = bool(response.first.terminated or response.first.truncated)
    return response

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    pl_policy_selected[0] = -1
    policy_features = []
    policy_active = False
    if result is not None and previous is not None and (state is not None) and (state.arm == arm) and (budget > 0) and (not state.terminated) and (not state.truncated) and (not result.terminated) and (not result.truncated):
        policy_features = [float(result.reached), min(2.0, result.steps_used / max(1, cap)), min(10.0, result.final_dist / max(1e-06, 0.01 * state.world_scale)), float(gripper < 0), float(previous.holding), min(1.0, max(0, previous.steps_left - budget) / 50.0), min(1.0, budget / 50.0), state.n_arms / 2.0, pl_repair_count[0] / 2.0]
        policy_active = bool(bool(result is not None and target is not None and (not result.reached) and (state.arm == arm) and (not state.terminated) and (not state.truncated) and (not result.terminated) and (not result.truncated) and (budget > 0)))
        pl_policy_selected[0] = pl_policy_choose(pl_policy_models, policy_features, 1, policy_active)
    print('POLICY_RELATIVE_CHOICE ' + json.dumps({'features': policy_features, 'baseline_active': policy_active, 'selected_index': pl_policy_selected[0], 'repair_invocations_before': pl_repair_count[0]}, sort_keys=True))
    return pl_policy_selected[0] >= 0

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    if pl_policy_selected[0] == 0:
        if result is None or target is None or budget < 2 or state.terminated or state.truncated or result.terminated or result.truncated or result.reached:
            return result
        if gripper < 0 and (not state.holding):
            return result
        progress = np.linalg.norm(np.asarray(result.start_xyz) - np.asarray(target)) - np.linalg.norm(np.asarray(result.final_xyz) - np.asarray(target))
        if progress <= 0.0002 * state.world_scale * max(1, result.steps_used):
            return result
        state = robo.state(arm=arm)
        remaining = int(min(budget, state.steps_left))
        if state.arm != arm or state.terminated or state.truncated or (remaining < 2):
            return result
        endpoint = np.asarray(target, dtype=float)
        distance = np.linalg.norm(endpoint - np.asarray(state.tip_pos))
        if distance <= max(0.0004 * state.world_scale, tol if tol is not None else 0.0002 * state.world_scale):
            return result
        if gripper >= 0:
            if state.holding or state.grasp_point is None or np.linalg.norm(endpoint - np.asarray(state.grasp_point)) > 0.01 * state.world_scale:
                return result
            steps = min(6, remaining - 20)
        else:
            if not state.holding:
                return result
            fixture = state.place_point is not None and np.linalg.norm(np.asarray(state.place_point)[:2] - np.asarray(state.desired_goal)[:2]) > 0.0002 * state.world_scale
            if fixture:
                if np.linalg.norm(endpoint[:2] - np.asarray(state.place_point)[:2]) > 0.005 * state.world_scale or endpoint[2] <= state.place_point[2] + 0.005 * state.world_scale:
                    return result
                steps = min(10, remaining - 7)
            else:
                if np.linalg.norm(endpoint - np.asarray(state.desired_goal)) > 0.005 * state.world_scale:
                    return result
                steps = min(10, remaining - 1)
        repair_speed = min(speed, 0.004 * state.world_scale) if speed is not None else 0.004 * state.world_scale
        if steps < 1 or repair_speed <= 0 or distance > steps * repair_speed * 0.6:
            return result
        result = robo.move_to(endpoint.tolist(), gripper=gripper, arm=arm, target_yaw=yaw if result.angle_reached else None, target_pitch=pitch if result.angle_reached else None, tol=tol, step_clip=repair_speed, max_steps=steps)
        return result
    if pl_policy_selected[0] == 1:
        if result is None or target is None or result.reached or result.terminated or result.truncated:
            return result
        if state.terminated or state.truncated or state.arm != arm or (budget < 1):
            return result
        steps = min(6, int(budget))
        result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=steps)
        return result
    if pl_policy_selected[0] == 2:
        if result is None or target is None or state.arm != arm:
            return result
        if state.terminated or state.truncated or result.terminated or result.truncated:
            return result
        if gripper is None or gripper < 0 or state.holding or (state.grasp_point is None):
            return result
        u = 0.01 * state.world_scale
        if u <= 0:
            return result
        endpoint = np.asarray(target, dtype=float)
        grasp = np.asarray(state.grasp_point, dtype=float).copy()
        tip = np.asarray(state.tip_pos, dtype=float)
        eps = float(tol) if tol is not None else 0.02 * u
        if np.linalg.norm(endpoint - grasp) > 0.25 * u:
            return result
        if np.linalg.norm(tip - grasp) <= eps:
            return result
        if tip[2] < grasp[2] - eps or tip[2] - grasp[2] > 1.8 * u:
            return result
        if np.linalg.norm(tip[:2] - grasp[:2]) > 0.3 * u:
            return result
        if state.jaw_opening < 0.3:
            return result
        place = np.asarray(state.place_point if state.place_point is not None else state.desired_goal, dtype=float)
        fixture = np.linalg.norm(place[:2] - np.asarray(state.desired_goal)[:2]) > 0.02 * u
        reserve = 32 if fixture else 24
        if state.n_arms == 2:
            other = robo.state(arm=1 - arm)
            if other.terminated or other.truncated or other.holding:
                return result
            reserve = 30
        elif state.n_arms != 1:
            return result
        available = int(min(budget, state.steps_left))
        limit = min(6, available - reserve)
        if limit < 3:
            return result
        start_step = state.step
        align_yaw = yaw
        align_pitch = pitch
        if result.rot_kind == 'yaw':
            align_pitch = None
            if state.object_yaw is not None:
                a = float(state.object_yaw)
                current = float(state.tip_euler[2])
                choices = [a, a + math.pi]
                errors = [abs(math.atan2(math.sin(v - current), math.cos(v - current))) for v in choices]
                align_yaw = choices[0] if errors[0] <= errors[1] else choices[1]
        else:
            align_yaw = None
        for phase in range(2):
            if state.terminated or state.truncated or state.holding or (state.grasp_point is None):
                return result
            spent = state.step - start_step
            left = int(min(state.steps_left, available - spent))
            allowance = min(limit - spent, left - reserve)
            if allowance < 1:
                return result
            live = np.asarray(state.grasp_point, dtype=float)
            tip = np.asarray(state.tip_pos, dtype=float)
            if np.linalg.norm(live - grasp) > 0.15 * u or tip[2] < live[2] - eps:
                return result
            if np.linalg.norm(tip[:2] - live[:2]) > 0.3 * u:
                return result
            waypoint = live.copy()
            clip = 0.4 * u
            steps = allowance
            if phase == 0 and tip[2] > live[2] + 0.35 * u:
                waypoint[2] += 0.25 * u
                clip = u
                steps = min(2, allowance - 2)
                if steps < 1:
                    return result
            elif phase == 0:
                continue
            before = tip.copy()
            result = robo.move_to(waypoint.tolist(), gripper=1, arm=arm, target_yaw=align_yaw, target_pitch=align_pitch, tol=tol, step_clip=clip, max_steps=int(steps))
            state = robo.state(arm=arm)
            if result.terminated or result.truncated or state.terminated or state.truncated:
                return result
            if np.linalg.norm(np.asarray(state.tip_pos) - before) < 0.01 * u and (not result.reached):
                return result
        return result
    if pl_policy_selected[0] == 3:
        if result is None or target is None or state.arm != arm:
            return result
        if state.terminated or state.truncated or result.terminated or result.truncated:
            return result
        if gripper is None or gripper >= 0 or (not state.holding):
            return result
        u = 0.01 * state.world_scale
        if u <= 0:
            return result
        endpoint = np.asarray(target, dtype=float).copy()
        tip = np.asarray(state.tip_pos, dtype=float)
        goal = np.asarray(state.desired_goal, dtype=float)
        place = np.asarray(state.place_point if state.place_point is not None else state.desired_goal, dtype=float)
        fixture = np.linalg.norm(place[:2] - goal[:2]) > 0.02 * u
        eps = float(tol) if tol is not None else 0.02 * u
        if np.linalg.norm(tip - endpoint) > 0.6 * u:
            return result
        if fixture:
            if state.object_pos is None:
                return result
            if np.linalg.norm(endpoint[:2] - place[:2]) > 0.4 * u:
                return result
            if endpoint[2] < place[2] + u or tip[2] < place[2] + u:
                return result
            if np.linalg.norm(endpoint[:2] - np.asarray(result.start_xyz)[:2]) < 0.5 * u:
                return result
            reserve = 7
            threshold = max(eps, 0.12 * u)
        else:
            if np.linalg.norm(endpoint - goal) > 0.25 * u:
                return result
            reserve = 2
            threshold = max(eps, 0.05 * u)
        if state.n_arms == 2:
            other = robo.state(arm=1 - arm)
            if other.terminated or other.truncated or other.holding:
                return result
        available = int(min(budget, state.steps_left))
        limit = min(4, available - reserve)
        if limit < 1:
            return result
        start_step = state.step
        height = float(tip[2])
        last_error = None
        for attempt in range(2):
            if state.terminated or state.truncated or (not state.holding):
                return result
            spent = state.step - start_step
            left = int(min(state.steps_left, available - spent))
            allowance = min(limit - spent, left - reserve)
            if allowance < 1:
                return result
            tip = np.asarray(state.tip_pos, dtype=float)
            goal = np.asarray(state.desired_goal, dtype=float)
            if fixture:
                if state.object_pos is None:
                    return result
                error = goal - np.asarray(state.object_pos, dtype=float)
                error[2] = 0.0
            else:
                error = goal - np.asarray(state.achieved_goal, dtype=float)
            magnitude = float(np.linalg.norm(error))
            if magnitude <= threshold or magnitude > 1.5 * u:
                return result
            if last_error is not None and magnitude >= last_error - 0.01 * u:
                return result
            clip = 0.5 * u if fixture else 0.4 * u
            if magnitude > 0.7 * clip * allowance:
                return result
            corrected = tip + error
            if fixture:
                corrected[2] = height
            if np.linalg.norm(corrected - endpoint) > 1.5 * u:
                return result
            steps = min(2, allowance)
            last_error = magnitude
            result = robo.move_to(corrected.tolist(), gripper=-1, arm=arm, target_yaw=None, target_pitch=None, tol=tol, step_clip=clip, max_steps=int(steps))
            state = robo.state(arm=arm)
            if result.terminated or result.truncated or state.terminated or state.truncated:
                return result
        return result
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
    ev_arm[0] = arm
    ev_last[arm] = [result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps]
    ev_action[0] = 'move'
    ev_terminal[0] = bool(result.terminated or result.truncated)
    return result
ev_last = [None for i in range(robo.n_arms)]
ev_arm = [0]
ev_action = ['none']
ev_terminal = [False]

def ev_snapshot(index):
    available = ev_last[ev_arm[0]] is not None
    features = []
    cached = None
    move = None
    remaining = 0
    arm = 0
    if available:
        result, target, gripper, arm, yaw, pitch, tol, speed, cap = ev_last[ev_arm[0]]
        previous = pl_cache[arm]
        available = previous is not None
        if available:
            age = max(0, pl_clock[0] - pl_cache_clock[arm])
            remaining = max(0, previous.steps_left - age)
            features = [float(result.reached), min(2.0, result.steps_used / max(1, cap)), min(10.0, result.final_dist / max(1e-06, 0.01 * robo.world_scale)), float(gripper < 0), float(previous.holding), min(1.0, age / 50.0), min(1.0, remaining / 50.0), robo.n_arms / 2.0, float(ev_action[0] == 'grip')]
            cached = {'step': previous.step, 'steps_left': previous.steps_left, 'arm': previous.arm, 'holding': previous.holding, 'tip_pos': previous.tip_pos, 'grasp_point': previous.grasp_point, 'object_pos': previous.object_pos, 'desired_goal': previous.desired_goal, 'achieved_goal': previous.achieved_goal, 'world_scale': previous.world_scale, 'place_point': previous.place_point}
            move = {'reached': result.reached, 'final_dist': result.final_dist, 'target_xyz': result.target_xyz, 'final_xyz': result.final_xyz, 'steps_used': result.steps_used, 'max_steps': result.max_steps}
    allowed = bool(available and (not ev_terminal[0]) and (remaining > 0) and (ev_action[0] != 'both'))
    print('EVOLUTION_CHECKPOINT ' + json.dumps({'index': index, 'step': pl_clock[0], 'features': features, 'allowed': allowed, 'remaining': remaining, 'arm': arm, 'last_action': ev_action[0], 'cached_state': cached, 'last_move': move}, sort_keys=True))

def ev_intervene(action):
    result, target, gripper, arm, yaw, pitch, tol, speed, cap = ev_last[ev_arm[0]]
    previous = pl_cache[arm]
    before = pl_clock[0]
    state = previous
    if action == 'check' or action == 'refresh':
        state = pl_observe(arm)
    if action == 'refresh':
        for other in range(robo.n_arms):
            if other != arm:
                pl_observe(other)
    age = max(0, pl_clock[0] - state.step)
    budget = max(0, state.steps_left - age)
    fired = action == 'repair' or pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget)
    repaired = False
    if fired and budget > 0 and (not state.terminated) and (not state.truncated) and (pl_repair_count[0] < 2):
        pl_repair_count[0] += 1
        result = pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget)
        after = pl_observe(arm)
        ev_terminal[0] = bool(after.terminated or after.truncated)
        ev_last[arm] = [result, target, gripper, arm, yaw, pitch, tol, speed, cap]
        repaired = True
    print('EVOLUTION_INTERVENTION ' + json.dumps({'action': action, 'fired': bool(fired), 'repair_invoked': repaired, 'steps': pl_clock[0] - before}, sort_keys=True))
pl_policy_models = [{'tree': {'kind': 'split', 'feature': 2, 'threshold': 0.40407998581623283, 'left': {'kind': 'split', 'feature': 6, 'threshold': 0.81, 'left': {'kind': 'split', 'feature': 1, 'threshold': 0.8875, 'left': {'kind': 'leaf', 'mean_effect': -0.009999999999999978, 'samples': 9, 'clusters': 5, 'positive_clusters': 0, 'intervene': False, 'contexts': [[1.0, 0.0, 0.0, 0.5, 0.5], [1.0, 1.0, 1.0, 0.5, 0.5]]}, 'right': {'kind': 'leaf', 'mean_effect': -0.015000000000000013, 'samples': 2, 'clusters': 2, 'positive_clusters': 0, 'intervene': False, 'contexts': []}}, 'right': {'kind': 'leaf', 'mean_effect': -0.4999999999999999, 'samples': 2, 'clusters': 2, 'positive_clusters': 0, 'intervene': False, 'contexts': [[1.0, 0.0, 0.0, 0.5, 0.0]]}}, 'right': {'kind': 'split', 'feature': 6, 'threshold': 0.69, 'left': {'kind': 'leaf', 'mean_effect': 0.96, 'samples': 3, 'clusters': 2, 'positive_clusters': 2, 'intervene': True, 'contexts': [[0.0, 0.0, 0.0, 0.5, 0.0]]}, 'right': {'kind': 'leaf', 'mean_effect': 0.4925, 'samples': 2, 'clusters': 2, 'positive_clusters': 1, 'intervene': False, 'contexts': []}}}, 'support': {'lower': [0.0, 0.375, 0.00014012513011623067, 0.0, 0.0, 0.0, 0.1, 0.5, 0.0], 'upper': [1.0, 1.0, 1.3084017236173044, 1.0, 1.0, 0.26, 0.88, 1.0, 0.5], 'margins': [0.0, 0.2, 0.5, 0.0, 0.0, 0.1, 0.15, 0.0, 0.0]}}, {'tree': {'kind': 'split', 'feature': 2, 'threshold': 1.2528591820063788, 'left': {'kind': 'split', 'feature': 5, 'threshold': 0.11, 'left': {'kind': 'split', 'feature': 0, 'threshold': 0.5, 'left': {'kind': 'leaf', 'mean_effect': 1.0025, 'samples': 2, 'clusters': 2, 'positive_clusters': 2, 'intervene': True, 'contexts': []}, 'right': {'kind': 'leaf', 'mean_effect': -0.00999999999999997, 'samples': 7, 'clusters': 4, 'positive_clusters': 0, 'intervene': False, 'contexts': [[1.0, 1.0, 1.0, 0.5, 0.5]]}}, 'right': {'kind': 'split', 'feature': 2, 'threshold': 0.0030062815773770155, 'left': {'kind': 'leaf', 'mean_effect': -0.010000000000000009, 'samples': 3, 'clusters': 2, 'positive_clusters': 0, 'intervene': False, 'contexts': [[1.0, 0.0, 0.0, 0.5, 0.5]]}, 'right': {'kind': 'leaf', 'mean_effect': -0.505, 'samples': 4, 'clusters': 4, 'positive_clusters': 0, 'intervene': False, 'contexts': [[0.0, 0.0, 0.0, 0.5, 0.0], [1.0, 0.0, 0.0, 0.5, 0.0]]}}}, 'right': {'kind': 'leaf', 'mean_effect': 0.965, 'samples': 2, 'clusters': 2, 'positive_clusters': 2, 'intervene': True, 'contexts': [[0.0, 0.0, 0.0, 0.5, 0.0]]}}, 'support': {'lower': [0.0, 0.375, 0.00014012513011623067, 0.0, 0.0, 0.0, 0.1, 0.5, 0.0], 'upper': [1.0, 1.0, 1.3084017236173044, 1.0, 1.0, 0.26, 0.88, 1.0, 0.5], 'margins': [0.0, 0.2, 0.5, 0.0, 0.0, 0.1, 0.15, 0.0, 0.0]}}, {'tree': {'kind': 'split', 'feature': 2, 'threshold': 1.2528591820063788, 'left': {'kind': 'split', 'feature': 6, 'threshold': 0.8400000000000001, 'left': {'kind': 'split', 'feature': 2, 'threshold': 0.40407998581623283, 'left': {'kind': 'leaf', 'mean_effect': -0.009999999999999983, 'samples': 11, 'clusters': 5, 'positive_clusters': 0, 'intervene': False, 'contexts': [[1.0, 0.0, 0.0, 0.5, 0.5], [1.0, 1.0, 1.0, 0.5, 0.5]]}, 'right': {'kind': 'leaf', 'mean_effect': 0.32333333333333325, 'samples': 3, 'clusters': 3, 'positive_clusters': 1, 'intervene': False, 'contexts': []}}, 'right': {'kind': 'leaf', 'mean_effect': -0.4999999999999999, 'samples': 2, 'clusters': 2, 'positive_clusters': 0, 'intervene': False, 'contexts': [[1.0, 0.0, 0.0, 0.5, 0.0]]}}, 'right': {'kind': 'leaf', 'mean_effect': 0.95, 'samples': 2, 'clusters': 2, 'positive_clusters': 2, 'intervene': True, 'contexts': [[0.0, 0.0, 0.0, 0.5, 0.0]]}}, 'support': {'lower': [0.0, 0.375, 0.00014012513011623067, 0.0, 0.0, 0.0, 0.1, 0.5, 0.0], 'upper': [1.0, 1.0, 1.3084017236173044, 1.0, 1.0, 0.26, 0.88, 1.0, 0.5], 'margins': [0.0, 0.2, 0.5, 0.0, 0.0, 0.1, 0.15, 0.0, 0.0]}}, {'tree': {'kind': 'split', 'feature': 6, 'threshold': 0.8400000000000001, 'left': {'kind': 'split', 'feature': 6, 'threshold': 0.13, 'left': {'kind': 'leaf', 'mean_effect': -0.013333333333333289, 'samples': 3, 'clusters': 3, 'positive_clusters': 0, 'intervene': False, 'contexts': []}, 'right': {'kind': 'leaf', 'mean_effect': -0.009999999999999993, 'samples': 13, 'clusters': 6, 'positive_clusters': 0, 'intervene': False, 'contexts': [[0.0, 0.0, 0.0, 0.5, 0.0], [1.0, 0.0, 0.0, 0.5, 0.5], [1.0, 1.0, 1.0, 0.5, 0.5]]}}, 'right': {'kind': 'leaf', 'mean_effect': -0.4999999999999999, 'samples': 2, 'clusters': 2, 'positive_clusters': 0, 'intervene': False, 'contexts': [[1.0, 0.0, 0.0, 0.5, 0.0]]}}, 'support': {'lower': [0.0, 0.375, 0.00014012513011623067, 0.0, 0.0, 0.0, 0.1, 0.5, 0.0], 'upper': [1.0, 1.0, 1.3084017236173044, 1.0, 1.0, 0.26, 0.88, 1.0, 0.5], 'margins': [0.0, 0.2, 0.5, 0.0, 0.0, 0.1, 0.15, 0.0, 0.0]}}]
pl_policy_selected = [-1]

def pl_policy_predict(model, x):
    """The exact same bounded numerical function is embedded in native code."""
    bounds = model['support']
    supported = True
    for i in range(9):
        if x[i] < bounds['lower'][i] - bounds['margins'][i] or x[i] > bounds['upper'][i] + bounds['margins'][i]:
            supported = False
    node = model['tree']
    for depth in range(6):
        if node['kind'] == 'leaf':
            break
        node = node['left'] if x[node['feature']] <= node['threshold'] else node['right']
    context = [x[0], x[3], x[4], x[7], x[8]]
    supported = bool(supported and context in node['contexts'])
    return {'supported': supported, 'intervene': bool(supported and node['intervene']), 'mean_effect': node['mean_effect']}

def pl_policy_choose(models, x, baseline_index, baseline_active):
    """Retain unsupported active baseline; otherwise select an estimated gain."""
    if x[8] >= 1.0:
        return -1
    predictions = [pl_policy_predict(model, x) for model in models]
    base = predictions[baseline_index]
    if baseline_active and (not base['supported']):
        return baseline_index
    selected = baseline_index if baseline_active else -1
    best = base['mean_effect'] if baseline_active else 0.0
    if best < 0.0:
        selected, best = (-1, 0.0)
    for index in range(len(predictions)):
        prediction = predictions[index]
        if prediction['intervene'] and prediction['mean_effect'] > best:
            selected, best = (index, prediction['mean_effect'])
    return selected