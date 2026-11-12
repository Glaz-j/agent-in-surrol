def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or not s.holding:
        return
    budget = int(s.steps_left)
    limit = min(5, budget - 11)
    if limit <= 0:
        return
    target = [float(s.place_point[0]), float(s.place_point[1]), float(s.tip_pos[2])]
    r = robo.move_to(target, gripper=-1, step_clip=0.03 * s.world_scale, tol=0.001 * s.world_scale, max_steps=limit)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))