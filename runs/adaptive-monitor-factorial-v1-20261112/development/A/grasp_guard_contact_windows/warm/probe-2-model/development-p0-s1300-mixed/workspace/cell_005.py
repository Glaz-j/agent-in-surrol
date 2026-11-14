def ev_model_repair():
    q = robo.state()
    if q.terminated or q.truncated or q.holding:
        return
    budget = int(q.steps_left)
    if budget < 23:
        return
    p = np.array(q.grasp_point, dtype=float)
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=q.object_yaw, step_clip=0.02 * q.world_scale, tol=0.001 * q.world_scale, max_steps=min(4, budget - 19))
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))