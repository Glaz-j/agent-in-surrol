def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 25:
        return
    g = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(g.tolist(), 1, arm=1, target_yaw=s.object_yaw, step_clip=0.10, tol=0.0025, max_steps=4)
    if r.terminated or r.truncated:
        return
    s = robo.state(arm=1)
    if s.terminated or s.truncated:
        return
    if np.linalg.norm(np.array(s.tip_pos) - np.array(s.grasp_point)) > 0.008:
        if s.steps_left < 25:
            return
        r = robo.move_to(list(s.grasp_point), 1, arm=1, target_yaw=s.object_yaw, step_clip=0.05, tol=0.0025, max_steps=2)
        if r.terminated or r.truncated:
            return
    r = robo.set_gripper(True, arm=1, steps=3)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))