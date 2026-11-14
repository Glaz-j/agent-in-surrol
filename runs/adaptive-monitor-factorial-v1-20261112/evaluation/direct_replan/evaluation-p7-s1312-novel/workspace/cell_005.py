def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding or s.steps_left < 5:
        return
    r = robo.set_gripper(False, arm=0, steps=2)
    if r.terminated or r.truncated:
        return
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 4:
        return
    r = robo.move_to(list(s.grasp_point), -1, arm=1, target_pitch=-math.pi / 6, step_clip=0.5 * 0.01 * s.world_scale, max_steps=2)
    if r.terminated or r.truncated:
        return
    s = robo.state(arm=1)
    if not s.terminated and not s.truncated and not s.holding and s.steps_left > 2:
        robo.set_gripper(True, arm=1, steps=1)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))