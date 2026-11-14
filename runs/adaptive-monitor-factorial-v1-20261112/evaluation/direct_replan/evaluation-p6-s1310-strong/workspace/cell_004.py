def ev_model_repair():
    q = robo.state()
    if q.terminated or q.truncated or q.holding:
        return
    budget = int(q.steps_left) - 21
    if budget <= 0:
        return
    r = robo.move_to(list(q.grasp_point), gripper=-1, target_yaw=q.object_yaw, tol=0.001 * q.world_scale, max_steps=min(3, budget))
    if r.terminated or r.truncated:
        return
    if budget - r.steps_used > 0:
        robo.set_gripper(True, steps=1)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))