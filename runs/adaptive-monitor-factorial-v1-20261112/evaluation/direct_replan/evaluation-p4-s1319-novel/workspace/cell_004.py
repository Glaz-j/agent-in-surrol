def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    remaining = int(current.steps_left)
    if remaining < 13:
        return
    target = np.array(current.grasp_point, dtype=float)
    target[2] += 0.002 * current.world_scale
    approach = robo.move_to(target.tolist(), gripper=1, target_yaw=current.object_yaw, step_clip=0.012 * current.world_scale, tol=0.0004 * current.world_scale, max_steps=min(5, remaining - 12))
    if approach.terminated or approach.truncated:
        return
    if approach.final_dist > 0.002 * current.world_scale:
        return
    closure = robo.set_gripper(True, steps=4)
    if closure.terminated or closure.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))