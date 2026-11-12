def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding or s.steps_left < 27:
        return
    restore = np.asarray(s.tip_pos, dtype=float).copy()
    grasp = np.asarray(s.grasp_point, dtype=float).copy()
    r = robo.move_to(grasp.tolist(), 1, arm=1, target_yaw=s.object_yaw, step_clip=0.10, tol=0.003, max_steps=4)
    if r.terminated or r.truncated:
        return
    if not r.reached:
        return
    r = robo.set_gripper(True, arm=1, steps=2)
    if r.terminated or r.truncated:
        return
    s = robo.state(arm=1)
    if s.terminated or s.truncated or not s.holding or s.steps_left < 22:
        return
    r = robo.move_to(restore.tolist(), -1, arm=1, step_clip=0.10, tol=0.003, max_steps=2)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))