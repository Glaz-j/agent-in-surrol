u = 0.05
g0 = np.array(s0.grasp_point)
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
handoff1 = np.array([g1[0], -0.025, high])
hover0 = g0 + (handoff1 - g1)
hover0[2] = 3.725
hover1 = g1 + np.array([0, 0, 0.08])
yaw0 = s0.object_yaw + math.pi
yaw1 = s1.object_yaw
print('plan', hover0, hover1, handoff1)
print(pl_both(hover0.tolist(), 1, hover1.tolist(), 1, target_angle0=yaw0, target_angle1=yaw1, step_clip=0.05, max_steps=9))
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
ev_snapshot(1)