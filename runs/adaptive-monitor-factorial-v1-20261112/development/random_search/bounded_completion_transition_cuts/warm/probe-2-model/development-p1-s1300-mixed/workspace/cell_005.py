def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 20:
        return
    g = np.array(s.grasp_point)
    p = np.array(s.place_point)
    scale = s.world_scale
    r = robo.move_to(g.tolist(), gripper=1, target_yaw=s.object_yaw + math.pi, step_clip=0.1 * scale, tol=0.001 * scale, max_steps=4)
    if r.terminated or r.truncated or not r.reached:
        return
    r = robo.set_gripper(True, steps=3)
    if r.terminated or r.truncated:
        return
    s = robo.state()
    if s.terminated or s.truncated or not s.holding or s.steps_left < 12:
        return
    p = np.array(s.place_point)
    waypoint = g + 0.85 * (p - g)
    waypoint[2] = g[2] + 0.035 * scale
    r = robo.move_to(waypoint.tolist(), gripper=-1, step_clip=0.1 * scale, tol=0.001 * scale, max_steps=min(5, s.steps_left - 9))
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))