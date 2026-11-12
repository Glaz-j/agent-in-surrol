def ev_model_repair():
    q = robo.state()
    if q.terminated or q.truncated or q.holding:
        return
    budget = min(4, int(q.steps_left) - 32)
    if budget <= 0:
        return
    p = np.array(q.grasp_point, dtype=float)
    p[2] += 0.005 * q.world_scale
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=q.object_yaw, step_clip=0.01 * q.world_scale, max_steps=budget)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))