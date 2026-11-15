"""Prospective hand-written regrasp comparator; not a learned contribution."""

GUARD = "result is not None and target is not None and state.arm == arm and not state.terminated and not state.truncated and not result.terminated and not result.truncated and budget > 0"
MISSING_GRASP = "gripper < 0 and not state.holding and budget >= 10 and float(target[2])-float(state.grasp_point[2]) > 0.008*state.world_scale"
MONITOR = '('+GUARD+') and (not result.reached or ('+MISSING_GRASP+'))'

# One bounded approach, descent, closure and return. A four-step reserve is
# deliberately simple; learning a useful continuation-aware reserve is separate.
BODY = '''if result is None or target is None or result.terminated or result.truncated or state.terminated or state.truncated or state.arm != arm or budget < 1:
    return result
missing = gripper < 0 and not state.holding and budget >= 10 and float(target[2])-float(state.grasp_point[2]) > 0.008*state.world_scale
if missing:
    stop = state.step + min(14, int(budget)-4)
    grasp = np.array(state.grasp_point, dtype=float)
    approach = grasp + np.array([0.0, 0.0, 0.006*state.world_scale])
    repair_speed = max(float(speed) if speed is not None else 0.0, 0.012*state.world_scale)
    result = robo.move_to(approach, gripper=1, arm=arm, target_yaw=state.object_yaw, target_pitch=pitch, tol=tol, step_clip=repair_speed, max_steps=min(4, stop-state.step))
    current = robo.state(arm=arm)
    if current.terminated or current.truncated or stop-current.step < 4:
        return result
    grasp = np.array(current.grasp_point, dtype=float)
    result = robo.move_to(grasp, gripper=1, arm=arm, target_yaw=current.object_yaw, target_pitch=pitch, tol=tol, step_clip=repair_speed, max_steps=min(3, stop-current.step-3))
    current = robo.state(arm=arm)
    if current.terminated or current.truncated or stop-current.step < 3 or not result.reached:
        return result
    robo.set_gripper(True, arm=arm, steps=2)
    current = robo.state(arm=arm)
    if current.terminated or current.truncated or stop-current.step < 1:
        return result
    result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=repair_speed, max_steps=min(6, stop-current.step))
elif not result.reached:
    result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=min(6, int(budget)))
return result'''
