def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 23:
        return
    p = np.array(s.grasp_point, dtype=float)
    yaw = float(s.object_yaw)
    hover = p.copy()
    hover[2] += 0.006 * s.world_scale
    r = robo.move_to(hover.tolist(), gripper=1, target_yaw=yaw, step_clip=0.01 * s.world_scale, max_steps=4)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=yaw, tol=0.0004 * s.world_scale, step_clip=0.006 * s.world_scale, max_steps=4)
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=4)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))