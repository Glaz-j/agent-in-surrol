live = pl_observe(0)
grab0 = np.array(live.grasp_point)
print(pl_move([grab0[0], grab0[1], 3.725], 1, arm=0, target_yaw=live.object_yaw + math.pi, step_clip=0.05, max_steps=3))
print(pl_move(grab0.tolist(), 1, arm=0, step_clip=0.02, max_steps=3))
print(pl_grip(True, arm=0, steps=3))
print(pl_grip(False, arm=1, steps=2))
print(pl_observe(0))
print(pl_observe(1))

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
ev_snapshot(5)