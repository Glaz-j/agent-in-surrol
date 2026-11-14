def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 22:
        return
    p = np.array(s.grasp_point, dtype=float)
    yaw = float(s.object_yaw)
    current_yaw = float(s.tip_euler[2])
    yaw = current_yaw + (yaw - current_yaw + math.pi / 2) % math.pi - math.pi / 2
    r = robo.set_gripper(False, steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=yaw, max_steps=min(8, int(s.steps_left) - 17))
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, steps=4)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))