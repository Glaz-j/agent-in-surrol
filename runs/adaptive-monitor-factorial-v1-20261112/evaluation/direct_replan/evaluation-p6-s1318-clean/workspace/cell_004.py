def ev_model_repair():
    q = robo.state()
    if q.terminated or q.truncated or q.success or q.holding:
        return
    available = int(q.steps_left) - 19
    if available < 7:
        return
    target = np.array(q.grasp_point, dtype=float)
    target[2] -= 0.001 * q.world_scale
    r = robo.set_gripper(False, steps=2)
    if r.terminated or r.truncated:
        return
    move_budget = min(4, available - 6)
    r = robo.move_to(target.tolist(), gripper=1, target_yaw=q.object_yaw, max_steps=move_budget)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, steps=4)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))