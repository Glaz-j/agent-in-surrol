p1 = pl_observe(1).tip_pos
print(pl_move([p1[0], p1[1], 3.725], 1, arm=1, step_clip=0.04, max_steps=2))
p = pl_observe(0).place_point
print(pl_move([p[0], p[1], 3.69066], -1, arm=0, step_clip=0.035, max_steps=5 + 3))
print(pl_observe(0))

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
ev_snapshot(6)