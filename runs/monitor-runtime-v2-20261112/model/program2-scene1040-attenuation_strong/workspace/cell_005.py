def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.holding or s.steps_left < 27:
        return
    point = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(point.tolist(), 0.25, arm=1, target_yaw=s.object_yaw, step_clip=0.065, max_steps=4)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, arm=1, steps=2)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))