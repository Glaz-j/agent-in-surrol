def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    budget = int(s.steps_left)
    if budget <= 16:
        return
    r = robo.set_gripper(False, steps=1)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(list(s.grasp_point), gripper=1, target_yaw=s.object_yaw, max_steps=min(6, budget - 17))
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=2)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))