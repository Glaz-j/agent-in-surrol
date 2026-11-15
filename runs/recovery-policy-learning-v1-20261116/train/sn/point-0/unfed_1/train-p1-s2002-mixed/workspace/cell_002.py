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
ev_snapshot(0)