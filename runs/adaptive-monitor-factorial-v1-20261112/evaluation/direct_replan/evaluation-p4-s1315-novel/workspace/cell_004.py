def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    remaining = int(current.steps_left)
    if remaining < 12:
        return
    point = np.array(current.grasp_point, dtype=float)
    approach = robo.move_to(point.tolist(), gripper=1, target_yaw=current.object_yaw, step_clip=0.04 * current.world_scale, tol=0.0002 * current.world_scale, max_steps=min(6, remaining - 11))
    if approach.terminated or approach.truncated:
        return
    remaining -= approach.steps_used
    if approach.final_dist > 0.001 * current.world_scale and remaining > 11:
        approach = robo.move_to(point.tolist(), gripper=1, target_yaw=current.object_yaw, step_clip=0.04 * current.world_scale, tol=0.0002 * current.world_scale, max_steps=1)
        if approach.terminated or approach.truncated:
            return
        remaining -= approach.steps_used
    if approach.final_dist <= 0.001 * current.world_scale and remaining >= 10:
        robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))