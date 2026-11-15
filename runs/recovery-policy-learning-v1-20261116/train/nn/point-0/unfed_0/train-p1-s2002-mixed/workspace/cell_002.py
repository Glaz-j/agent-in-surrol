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
    if gripper >= 0 or not state.holding or state.grasp_point is None:
        return result
    u = 0.01 * state.world_scale
    if u <= 0:
        return result
    endpoint = np.asarray(target, dtype=float)
    goal = np.asarray(state.desired_goal, dtype=float)
    place = np.asarray(state.place_point if state.place_point is not None else state.desired_goal, dtype=float)
    fixture = np.linalg.norm(place[:2] - goal[:2]) > 0.02 * u
    if fixture:
        if np.linalg.norm(endpoint[:2] - place[:2]) > 0.6 * u or endpoint[2] < place[2] + u:
            return result
        reserve = 7
    else:
        if state.n_arms != 1 or np.linalg.norm(endpoint - goal) > 0.3 * u:
            return result
        reserve = 2
    if np.linalg.norm(np.asarray(state.tip_pos) - endpoint) > u:
        return result
    available = int(min(budget, state.steps_left))
    start_step = state.step
    limit = min(6, available - reserve)
    if limit < 2:
        return result
    precision = min(float(tol), 0.02 * u) if tol is not None else 0.02 * u
    if precision <= 0:
        return result
    for attempt in range(3):
        if state.terminated or state.truncated or (not state.holding) or (state.grasp_point is None):
            return result
        spent = state.step - start_step
        left = int(min(state.steps_left, available - spent))
        steps = min(2, limit - spent, left - reserve)
        if steps < 1:
            return result
        tip = np.asarray(state.tip_pos, dtype=float)
        if fixture:
            if state.place_point is None:
                return result
            error = np.asarray(state.place_point, dtype=float) - np.asarray(state.grasp_point, dtype=float)
            error[2] = 0.0
            command = tip + error
            command[2] = endpoint[2]
        else:
            error = np.asarray(state.desired_goal, dtype=float) - np.asarray(state.achieved_goal, dtype=float)
            command = tip + error
        magnitude = float(np.linalg.norm(error))
        if magnitude <= max(precision, 0.04 * u) or magnitude > 1.5 * u:
            return result
        result = robo.move_to(command.tolist(), gripper=-1, arm=arm, target_yaw=None, target_pitch=None, tol=precision, step_clip=0.4 * u, max_steps=int(steps))
        state = robo.state(arm=arm)
        if result.terminated or result.truncated or state.terminated or state.truncated:
            return result
        if not state.holding or state.grasp_point is None:
            return result
        if fixture:
            if state.place_point is None:
                return result
            after = np.linalg.norm(np.asarray(state.place_point)[:2] - np.asarray(state.grasp_point)[:2])
        else:
            after = np.linalg.norm(np.asarray(state.desired_goal) - np.asarray(state.achieved_goal))
        if after >= magnitude - 0.01 * u:
            return result
    return result
ev_snapshot(0)