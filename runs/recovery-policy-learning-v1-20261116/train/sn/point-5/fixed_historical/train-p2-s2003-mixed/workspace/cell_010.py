live = pl_observe(0)
grab0 = np.array(live.grasp_point)
print(pl_move([grab0[0], grab0[1], 3.725], 1, arm=0, target_yaw=live.object_yaw + math.pi, step_clip=0.05, max_steps=3))
print(pl_move(grab0.tolist(), 1, arm=0, step_clip=0.02, max_steps=3))
print(pl_grip(True, arm=0, steps=3))
print(pl_grip(False, arm=1, steps=2))
print(pl_observe(0))
print(pl_observe(1))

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
ev_snapshot(5)