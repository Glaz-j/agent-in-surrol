def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding or s.steps_left < 32:
        return
    p = np.array(s.grasp_point)
    d = float(np.linalg.norm(p - np.array(s.tip_pos)))
    if d <= 0.008:
        robo.set_gripper(True, arm=1, steps=2)
        return
    r = robo.set_gripper(False, arm=1, steps=1)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(p, 1, arm=1, target_yaw=s.object_yaw, step_clip=0.025, max_steps=2)
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, arm=1, steps=2)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))