def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 12:
        return
    p = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.1 * s.world_scale, tol=0.0006 * s.world_scale, max_steps=min(6, s.steps_left - 10))
    if r.terminated or r.truncated:
        return
    c = robo.set_gripper(True, steps=2)
    if c.terminated or c.truncated:
        return
    if not c.grasp_constraint and s.steps_left - r.steps_used - c.steps_used > 9:
        robo.set_gripper(True, steps=1)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))