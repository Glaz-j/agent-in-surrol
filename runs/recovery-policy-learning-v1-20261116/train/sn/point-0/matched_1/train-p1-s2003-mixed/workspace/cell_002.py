s = pl_observe()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('Plan: hover and align ~10 steps; descend ~9; close 4; lift ~9; transport ~6; release 6. high=', high)
print(pl_move([g[0], g[1], g[2] + 2.5 * u], gripper=1, target_yaw=yaw, step_clip=1.0 * u, max_steps=13))

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(True)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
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
ev_snapshot(0)