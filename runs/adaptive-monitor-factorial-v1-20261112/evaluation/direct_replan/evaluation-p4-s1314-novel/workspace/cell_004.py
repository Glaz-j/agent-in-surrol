def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    remaining = int(current.steps_left)
    if remaining < 12:
        return
    point = np.array(current.grasp_point, dtype=float)
    move = robo.move_to(point.tolist(), gripper=1, target_yaw=current.object_yaw, step_clip=0.02 * current.world_scale, tol=0.0002 * current.world_scale, max_steps=min(5, remaining - 12))
    if move.terminated or move.truncated:
        return
    remaining -= int(move.steps_used)
    closing_steps = min(7, remaining - 8)
    if closing_steps > 0:
        robo.set_gripper(True, steps=closing_steps)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))