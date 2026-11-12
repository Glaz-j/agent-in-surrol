def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.steps_left < 24:
        return
    if s.holding:
        return
    g = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(g.tolist(), 1, arm=1, target_yaw=s.object_yaw, step_clip=0.10, tol=0.003, max_steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, arm=1, steps=3)
    if r.terminated or r.truncated or not r.grasp_constraint:
        return
    h = g.copy()
    h[1] = -0.025
    h[2] += 0.15
    r = robo.move_to(h.tolist(), -1, arm=1, step_clip=0.15, tol=0.003, max_steps=2)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))