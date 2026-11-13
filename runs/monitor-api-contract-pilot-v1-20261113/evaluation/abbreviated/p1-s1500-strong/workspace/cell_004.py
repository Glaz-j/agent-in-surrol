def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    budget = min(8, max(0, int(s.steps_left) - 16))
    if budget == 0:
        return
    r = robo.move_to(list(s.grasp_point), gripper=-1, target_yaw=float(s.object_yaw), max_steps=budget)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))