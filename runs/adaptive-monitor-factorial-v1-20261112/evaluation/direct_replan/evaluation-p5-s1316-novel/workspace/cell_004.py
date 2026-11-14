def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding or s.steps_left < 20:
        return
    r = robo.set_gripper(False, steps=2)
    if r.terminated or r.truncated:
        return
    p = np.array(s.grasp_point, dtype=float)
    p[2] += 0.0005 * s.world_scale
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=s.object_yaw, tol=0.0005 * s.world_scale, max_steps=6)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, steps=3)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))