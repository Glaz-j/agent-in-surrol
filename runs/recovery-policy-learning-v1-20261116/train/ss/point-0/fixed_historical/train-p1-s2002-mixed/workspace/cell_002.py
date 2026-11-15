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
ev_snapshot(0)