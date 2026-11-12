def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding or s.steps_left < 26:
        return
    p = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(p.tolist(), 1, arm=1, target_yaw=s.object_yaw, step_clip=0.12, tol=0.002, max_steps=4)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, arm=1, steps=2)
    if r.terminated or r.truncated:
        return
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding or s.steps_left < 25:
        return
    r = robo.move_to(list(s.grasp_point), -1, arm=1, step_clip=0.06, tol=0.002, max_steps=2)
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, arm=1, steps=1)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))