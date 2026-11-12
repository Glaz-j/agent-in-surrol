def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding or s.steps_left < 26:
        return
    g = np.array(s.grasp_point, dtype=float)
    a = g.copy()
    a[2] += 0.025
    r = robo.move_to(a.tolist(), 1, arm=1, target_yaw=s.object_yaw, step_clip=0.075, max_steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(g.tolist(), -1, arm=1, target_yaw=s.object_yaw, step_clip=0.04, tol=0.002, max_steps=3)
    if r.terminated or r.truncated:
        return
    s = robo.state(arm=1)
    if not s.terminated and not s.truncated and not s.holding and s.steps_left >= 25:
        robo.set_gripper(True, arm=1, steps=2)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))