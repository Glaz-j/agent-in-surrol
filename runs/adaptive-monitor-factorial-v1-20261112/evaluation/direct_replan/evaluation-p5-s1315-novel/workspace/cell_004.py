def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding or s.steps_left < 24:
        return
    p = np.array(s.grasp_point, dtype=float)
    a = float(s.object_yaw)
    h = p.copy()
    h[2] += 0.006 * s.world_scale
    r = robo.move_to(h.tolist(), gripper=1, target_yaw=a, tol=0.0006 * s.world_scale, max_steps=6)
    if r.terminated or r.truncated:
        return
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left < 18:
        return
    p = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=float(s.object_yaw), tol=0.0006 * s.world_scale, max_steps=3)
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))