def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding or s.steps_left < 27:
        return
    raised = np.array(s.tip_pos, dtype=float)
    grasp = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(grasp.tolist(), 1, arm=1, target_yaw=s.object_yaw, step_clip=0.075, tol=0.001, max_steps=5)
    if r.terminated or r.truncated:
        return
    if r.final_dist > 0.008:
        return
    c = robo.set_gripper(True, arm=1, steps=2)
    if c.terminated or c.truncated:
        return
    s = robo.state(arm=1)
    if s.terminated or s.truncated or not s.holding:
        return
    if s.steps_left > 21:
        robo.move_to(raised.tolist(), -1, arm=1, step_clip=0.075, tol=0.002, max_steps=min(4, s.steps_left - 21))
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))