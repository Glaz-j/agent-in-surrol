def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding:
        return
    p = list(s.grasp_point)
    r = robo.move_to(p, 1, arm=1, step_clip=0.025, max_steps=4)
    if r.terminated or r.truncated:
        return
    if r.reached:
        robo.set_gripper(True, arm=1, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))