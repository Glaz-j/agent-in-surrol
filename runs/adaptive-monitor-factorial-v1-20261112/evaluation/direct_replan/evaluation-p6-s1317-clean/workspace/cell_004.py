def ev_model_repair():
    q = robo.state()
    if q.terminated or q.truncated or q.holding:
        return
    if q.steps_left < 27:
        if q.steps_left >= 23:
            robo.set_gripper(True, steps=2)
        return
    r = robo.set_gripper(False, steps=2)
    if r.terminated or r.truncated:
        return
    t = np.array(q.grasp_point, dtype=float)
    t[2] -= 0.001 * q.world_scale
    r = robo.move_to(t.tolist(), gripper=1, target_yaw=q.object_yaw, max_steps=3)
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))