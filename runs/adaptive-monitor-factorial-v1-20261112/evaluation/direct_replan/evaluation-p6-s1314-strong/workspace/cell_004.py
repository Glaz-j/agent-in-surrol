def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    budget = min(3, max(0, int(current.steps_left) - 21))
    if budget <= 0:
        return
    result = robo.move_to(list(current.grasp_point), gripper=-1, target_yaw=current.object_yaw, tol=0.001 * current.world_scale, max_steps=budget)
    if result.terminated or result.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))