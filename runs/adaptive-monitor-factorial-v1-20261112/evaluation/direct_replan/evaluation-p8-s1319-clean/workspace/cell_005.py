def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding:
        return
    budget = min(8, max(0, int(s.steps_left) - 27))
    if budget < 5:
        return
    r = robo.set_gripper(False, arm=1, steps=2)
    budget -= r.steps_used
    if r.terminated or r.truncated:
        return
    s = robo.state(arm=1)
    if s.terminated or s.truncated:
        return
    r = robo.move_to(np.array(s.grasp_point), 1, arm=1, target_yaw=s.object_yaw, tol=0.001, step_clip=0.025, max_steps=min(3, budget - 2))
    budget -= r.steps_used
    if r.terminated or r.truncated:
        return
    if budget >= 2:
        robo.set_gripper(True, arm=1, steps=min(3, budget))
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))