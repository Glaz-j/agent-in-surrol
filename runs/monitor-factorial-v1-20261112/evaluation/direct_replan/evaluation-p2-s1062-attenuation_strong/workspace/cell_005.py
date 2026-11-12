def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.steps_left < 23:
        return
    if s.holding:
        return
    high_z = float(s.tip_pos[2])
    g = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(g.tolist(), 1, arm=1, step_clip=0.18, max_steps=2)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, arm=1, steps=2)
    if r.terminated or r.truncated:
        return
    s = robo.state(arm=1)
    if s.terminated or s.truncated or not s.holding:
        return
    recovery = [float(s.tip_pos[0]), -0.04, high_z]
    r = robo.move_to(recovery, -1, arm=1, step_clip=0.18, max_steps=3)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))