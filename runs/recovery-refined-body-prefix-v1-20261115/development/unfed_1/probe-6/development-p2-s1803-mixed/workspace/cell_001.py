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
    return bool(True)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    if result is None or target is None or state.arm != arm:
        return result
    if state.terminated or state.truncated or result.terminated or result.truncated:
        return result
    if state.n_arms != 1 or gripper < 0 or state.holding or (state.grasp_point is None):
        return result
    if state.jaw_opening < 0.45 or result.rot_kind != 'yaw':
        return result
    u = 0.01 * state.world_scale
    if u <= 0:
        return result
    endpoint = np.asarray(target, dtype=float)
    grasp = np.asarray(state.grasp_point, dtype=float)
    tip = np.asarray(state.tip_pos, dtype=float)
    precision = min(float(tol), 0.02 * u) if tol is not None else 0.02 * u
    if precision <= 0:
        return result
    if np.linalg.norm(endpoint - grasp) > 0.3 * u:
        return result
    if tip[2] < grasp[2] - precision or tip[2] > grasp[2] + u:
        return result
    if np.linalg.norm(tip[:2] - grasp[:2]) > 0.6 * u:
        return result
    align = yaw
    angle_error = 0.0
    if state.object_yaw is not None:
        current = float(state.tip_euler[2])
        a = float(state.object_yaw)
        candidates = [a, a + math.pi]
        errors = [abs(math.atan2(math.sin(v - current), math.cos(v - current))) for v in candidates]
        choice = 0 if errors[0] <= errors[1] else 1
        align = candidates[choice]
        angle_error = errors[choice]
    if np.linalg.norm(tip[:2] - grasp[:2]) <= 0.08 * u and angle_error <= 0.1:
        return result
    if angle_error > 1.1:
        return result
    place = np.asarray(state.place_point if state.place_point is not None else state.desired_goal, dtype=float)
    goal = np.asarray(state.desired_goal, dtype=float)
    fixture = np.linalg.norm(place[:2] - goal[:2]) > 0.02 * u
    lifted = endpoint.copy()
    lifted[2] += 3.5 * u
    if fixture:
        travel = int(math.ceil(np.linalg.norm(place[:2] - lifted[:2]) / (0.8 * u)))
        reserve = 4 + 9 + travel + 6 + 3
    else:
        travel = int(math.ceil(np.linalg.norm(goal - lifted) / (0.4 * u)))
        reserve = 4 + 9 + travel + 3
    available = int(min(budget, state.steps_left))
    start_step = state.step
    height = max(tip[2], grasp[2]) + 0.6 * u
    required = 2 + 2 + int(math.ceil((height - grasp[2]) / (0.4 * u))) + 1
    limit = min(9, available - reserve)
    if limit < required:
        return result
    anchor = grasp.copy()
    for phase in range(3):
        if state.terminated or state.truncated or state.holding or (state.grasp_point is None):
            return result
        spent = state.step - start_step
        left = int(min(state.steps_left, available - spent))
        live = np.asarray(state.grasp_point, dtype=float)
        if np.linalg.norm(live - anchor) > 0.15 * u:
            return result
        if phase == 0:
            command = np.asarray(state.tip_pos, dtype=float).copy()
            command[2] = height
            phase_cap = 2
            clip = 0.6 * u
            pending = required - 2
        elif phase == 1:
            command = live.copy()
            command[2] = height
            phase_cap = 2
            clip = 0.6 * u
            pending = int(math.ceil((height - live[2]) / (0.4 * u))) + 1
        else:
            command = live.copy()
            phase_cap = 5
            clip = 0.4 * u
            pending = 0
        steps = min(phase_cap, limit - spent - pending, left - reserve - pending)
        if steps < 1:
            return result
        result = robo.move_to(command.tolist(), gripper=1, arm=arm, target_yaw=align, target_pitch=None, tol=precision, step_clip=clip, max_steps=int(steps))
        state = robo.state(arm=arm)
        if result.terminated or result.truncated or state.terminated or state.truncated:
            return result
        if not result.reached:
            return result
        if phase == 1 and (not result.angle_reached):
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
            features = [float(result.reached), min(2.0, result.steps_used / max(1, cap)), min(10.0, result.final_dist / max(0.000001, 0.01 * robo.world_scale)), float(gripper < 0), float(previous.holding), min(1.0, age / 50.0), min(1.0, remaining / 50.0), robo.n_arms / 2.0, float(ev_action[0] == 'grip')]
            cached = {'step':previous.step, 'steps_left':previous.steps_left, 'arm':previous.arm, 'holding':previous.holding, 'tip_pos':previous.tip_pos, 'grasp_point':previous.grasp_point, 'object_pos':previous.object_pos, 'desired_goal':previous.desired_goal, 'achieved_goal':previous.achieved_goal, 'world_scale':previous.world_scale, 'place_point':previous.place_point}
            move = {'reached':result.reached, 'final_dist':result.final_dist, 'target_xyz':result.target_xyz, 'final_xyz':result.final_xyz, 'steps_used':result.steps_used, 'max_steps':result.max_steps}
    allowed = bool(available and not ev_terminal[0] and remaining > 0 and ev_action[0] != 'both')
    print('EVOLUTION_CHECKPOINT ' + json.dumps({'index':index, 'step':pl_clock[0], 'features':features, 'allowed':allowed, 'remaining':remaining, 'arm':arm, 'last_action':ev_action[0], 'cached_state':cached, 'last_move':move}, sort_keys=True))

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
    if fired and budget > 0 and not state.terminated and not state.truncated and pl_repair_count[0] < 2:
        pl_repair_count[0] += 1
        result = pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget)
        after = pl_observe(arm)
        ev_terminal[0] = bool(after.terminated or after.truncated)
        ev_last[arm] = [result, target, gripper, arm, yaw, pitch, tol, speed, cap]
        repaired = True
    print('EVOLUTION_INTERVENTION ' + json.dumps({'action':action, 'fired':bool(fired), 'repair_invoked':repaired, 'steps':pl_clock[0]-before}, sort_keys=True))
