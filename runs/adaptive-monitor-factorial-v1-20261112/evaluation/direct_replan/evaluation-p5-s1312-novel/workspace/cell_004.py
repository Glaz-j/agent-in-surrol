def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 19:
        return
    p = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=float(s.object_yaw), step_clip=0.01 * s.world_scale, max_steps=min(8, s.steps_left - 15))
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