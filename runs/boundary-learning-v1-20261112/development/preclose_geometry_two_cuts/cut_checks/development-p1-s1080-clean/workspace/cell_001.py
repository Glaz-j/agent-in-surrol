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
    return bool(bool(not (state.terminated or state.truncated or result.terminated or result.truncated) and state.arm == arm and (state.n_arms == 2 and gripper > 0 and (not state.holding) and (state.grasp_point is not None) and result.angle_reached and (min(budget, state.steps_left) >= 21) and (result.start_xyz[2] - target[2] > 0.001 * state.world_scale) and (np.linalg.norm(np.asarray(target) - np.asarray(state.grasp_point)) <= 0.008 * state.world_scale) and (0.0006 * state.world_scale < np.linalg.norm(np.asarray(state.tip_pos) - np.asarray(state.grasp_point)) <= 0.008 * state.world_scale) or (gripper < 0 and state.holding and (min(budget, state.steps_left) >= 8) and (result.reached or np.linalg.norm(np.asarray(result.start_xyz) - np.asarray(target)) - np.linalg.norm(np.asarray(state.tip_pos) - np.asarray(target)) > 0.0005 * state.world_scale * max(1, result.steps_used)) and (state.place_point is not None and np.linalg.norm(np.asarray(state.place_point)[:2] - np.asarray(state.desired_goal)[:2]) > 0.0002 * state.world_scale and (np.linalg.norm(np.asarray(target)[:2] - np.asarray(state.place_point)[:2]) <= 0.005 * state.world_scale) and (target[2] > state.place_point[2] + 0.005 * state.world_scale) and (max(0.001 * state.world_scale, 2 * (tol if tol is not None else 0.0002 * state.world_scale)) < np.linalg.norm(np.asarray(state.desired_goal)[:2] - np.asarray(state.achieved_goal)[:2]) <= min(5, int(min(budget, state.steps_left)) - 7) * 0.002 * state.world_scale) or ((state.place_point is None or np.linalg.norm(np.asarray(state.place_point)[:2] - np.asarray(state.desired_goal)[:2]) <= 0.0002 * state.world_scale) and np.linalg.norm(np.asarray(target) - np.asarray(state.desired_goal)) <= 0.005 * state.world_scale and (max(0.001 * state.world_scale, 2 * (tol if tol is not None else 0.0002 * state.world_scale)) < np.linalg.norm(np.asarray(state.desired_goal) - np.asarray(state.achieved_goal)) <= min(5, int(min(budget, state.steps_left)) - 7) * 0.002 * state.world_scale)))))))

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    remaining = int(min(budget, state.steps_left))
    if state.terminated or state.truncated or result.terminated or result.truncated or (state.arm != arm):
        return result
    if gripper > 0:
        if state.n_arms != 2 or state.holding or state.grasp_point is None or (remaining < 21) or (not result.angle_reached):
            return result
        if result.start_xyz[2] - target[2] <= 0.001 * state.world_scale:
            return result
        if np.linalg.norm(np.asarray(target) - np.asarray(state.grasp_point)) > 0.008 * state.world_scale:
            return result
        other = robo.state(arm=1 - arm)
        if other.terminated or other.truncated or (not other.holding):
            return result
        state = robo.state(arm=arm)
        remaining = int(min(remaining, other.steps_left, state.steps_left))
        if state.terminated or state.truncated or state.holding or (state.grasp_point is None) or (remaining < 21):
            return result
        scale = state.world_scale
        point = np.asarray(state.grasp_point, dtype=float)
        distance = np.linalg.norm(np.asarray(state.tip_pos) - point)
        if not 0.0006 * scale < distance <= 0.008 * scale or np.linalg.norm(np.asarray(target) - point) > 0.008 * scale:
            return result
        steps = min(5, remaining - 17)
        hover = point.copy()
        hover[2] = max(state.tip_pos[2], point[2]) + 0.002 * scale
        path = np.linalg.norm(hover - np.asarray(state.tip_pos)) + np.linalg.norm(hover - point)
        if path > steps * 0.002 * scale:
            return result
        result = robo.move_to(hover.tolist(), gripper=1, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=0.004 * scale, max_steps=2)
        steps = steps - result.steps_used
        if result.terminated or result.truncated or steps < 1:
            return result
        result = robo.move_to(point.tolist(), gripper=1, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=0.003 * scale, max_steps=steps)
        return result
    if gripper >= 0 or not state.holding or remaining < 8:
        return result
    steps = min(5, remaining - 7)
    scale = state.world_scale
    fixture = state.place_point is not None and np.linalg.norm(np.asarray(state.place_point)[:2] - np.asarray(state.desired_goal)[:2]) > 0.0002 * scale
    correction = np.asarray(state.desired_goal, dtype=float) - np.asarray(state.achieved_goal, dtype=float)
    if fixture:
        if np.linalg.norm(np.asarray(target)[:2] - np.asarray(state.place_point)[:2]) > 0.005 * scale or target[2] <= state.place_point[2] + 0.005 * scale:
            return result
        error = np.linalg.norm(correction[:2])
    else:
        if np.linalg.norm(np.asarray(target) - np.asarray(state.desired_goal)) > 0.005 * scale:
            return result
        error = np.linalg.norm(correction)
    if not max(0.001 * scale, 2 * (tol if tol is not None else 0.0002 * scale)) < error <= steps * 0.002 * scale:
        return result
    if not result.reached and np.linalg.norm(np.asarray(result.start_xyz) - np.asarray(target)) - np.linalg.norm(np.asarray(state.tip_pos) - np.asarray(target)) <= 0.0005 * scale * max(1, result.steps_used):
        return result
    endpoint = np.asarray(state.tip_pos, dtype=float) + correction
    if fixture:
        endpoint[2] = target[2]
    result = robo.move_to(endpoint.tolist(), gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=0.004 * scale, max_steps=steps)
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
