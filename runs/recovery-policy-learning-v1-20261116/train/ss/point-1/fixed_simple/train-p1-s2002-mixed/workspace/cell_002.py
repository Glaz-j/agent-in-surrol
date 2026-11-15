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
    return bool(bool(result is not None and target is not None and (not result.reached) and (state.arm == arm) and (not state.terminated) and (not state.truncated) and (not result.terminated) and (not result.truncated) and (budget > 0)))

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    if result is None or target is None or result.reached or result.terminated or result.truncated:
        return result
    if state.terminated or state.truncated or state.arm != arm or (budget < 1):
        return result
    steps = min(6, int(budget))
    result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=steps)
    return result
ev_snapshot(0)