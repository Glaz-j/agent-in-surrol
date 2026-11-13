def ev_model_repair():
    q = robo.state()
    if q.terminated or q.truncated or q.holding:
        return
    reserve = 15
    available = int(q.steps_left) - reserve
    if available < 4:
        robo.set_gripper(True, steps=1)
        return
    r = robo.set_gripper(False, steps=1)
    if r.terminated or r.truncated:
        return
    p = np.array(q.grasp_point, dtype=float)
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=q.object_yaw, step_clip=0.01 * q.world_scale, max_steps=min(3, available - 3))
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=2)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))