def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding or s.steps_left < 27:
        return
    g = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(g.tolist(), 1, arm=1, target_yaw=s.object_yaw, step_clip=0.18, tol=0.001, max_steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(g.tolist(), -1, arm=1, step_clip=0.08, tol=0.001, max_steps=2)
    if r.terminated or r.truncated:
        return
    c = robo.set_gripper(True, arm=1, steps=1)
    if c.terminated or c.truncated:
        return
    s = robo.state(arm=1)
    if s.terminated or s.truncated or not s.holding or s.steps_left < 23:
        return
    p = np.array(s.tip_pos, dtype=float)
    p[1] = -0.025
    p[2] = g[2] + 0.15
    robo.move_to(p.tolist(), -1, arm=1, step_clip=0.18, tol=0.002, max_steps=2)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))