def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding:
        return
    r = robo.move_to(list(s.grasp_point), 1, arm=1, step_clip=0.05, max_steps=3)
    if r.terminated or r.truncated:
        return
    if r.reached:
        robo.set_gripper(True, arm=1, steps=2)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))