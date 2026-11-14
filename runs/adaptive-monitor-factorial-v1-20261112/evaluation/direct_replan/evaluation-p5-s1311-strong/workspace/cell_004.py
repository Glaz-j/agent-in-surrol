def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 25:
        return
    p = np.array(s.grasp_point)
    yaw = float(s.object_yaw)
    current_yaw = float(s.tip_euler[2])
    yaw += round((current_yaw - yaw) / math.pi) * math.pi
    r = robo.set_gripper(False, steps=2)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=yaw, max_steps=6)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, steps=3)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))