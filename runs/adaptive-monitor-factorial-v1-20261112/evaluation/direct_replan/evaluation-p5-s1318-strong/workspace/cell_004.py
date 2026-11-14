def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    remaining = int(s.steps_left)
    if remaining < 20:
        return
    p = np.array(s.grasp_point, dtype=float)
    yaw = float(s.object_yaw)
    r = robo.set_gripper(False, steps=2)
    if r.terminated or r.truncated:
        return
    remaining -= r.steps_used
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=yaw, max_steps=min(7, remaining - 17))
    if r.terminated or r.truncated:
        return
    remaining -= r.steps_used
    if remaining > 17:
        robo.set_gripper(True, steps=min(4, remaining - 14))
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))