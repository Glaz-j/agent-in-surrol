def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    budget = min(4, max(0, int(current.steps_left) - 32))
    if budget == 0:
        return
    unit = 0.01 * current.world_scale
    point = np.array(current.grasp_point, dtype=float)
    tip = np.array(current.tip_pos, dtype=float)
    hover = point.copy()
    hover[2] += 0.6 * unit
    if tip[2] <= hover[2] or np.linalg.norm(tip[:2] - point[:2]) > unit:
        return
    robo.move_to(hover.tolist(), gripper=1, arm=current.arm, target_yaw=current.object_yaw, step_clip=unit, tol=0.1 * unit, max_steps=budget)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))