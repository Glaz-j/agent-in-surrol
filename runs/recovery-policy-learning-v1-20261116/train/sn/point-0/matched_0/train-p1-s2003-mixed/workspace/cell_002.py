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
ev_snapshot(0)