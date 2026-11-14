def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left < 7:
        return
    scale = s.world_scale
    if not s.holding:
        p = np.array(s.grasp_point, dtype=float)
        r = robo.move_to(p.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.1 * scale, tol=0.001 * scale, max_steps=min(6, s.steps_left - 6))
        if r.terminated or r.truncated:
            return
        r = robo.set_gripper(True, steps=3)
        if r.terminated or r.truncated:
            return
        s = robo.state()
        if s.terminated or s.truncated or not s.holding:
            return
    if s.steps_left <= 4:
        return
    tip = np.array(s.tip_pos, dtype=float)
    held = np.array(s.achieved_goal, dtype=float)
    target = np.array(s.desired_goal, dtype=float) + tip - held
    v = target - tip
    d = float(np.linalg.norm(v))
    if d > 0.003 * scale:
        target = target - v / d * (0.003 * scale)
        r = robo.move_to(target.tolist(), gripper=-1, step_clip=0.1 * scale, tol=0.001 * scale, max_steps=min(7, s.steps_left - 4))
        if r.terminated or r.truncated:
            return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))