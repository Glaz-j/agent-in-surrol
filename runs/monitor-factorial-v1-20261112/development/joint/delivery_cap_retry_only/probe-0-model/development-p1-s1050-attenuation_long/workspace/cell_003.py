def ev_model_repair():
    s_now = robo.state()
    if s_now.terminated or s_now.truncated or s_now.holding:
        return
    if s_now.steps_left < 33:
        return
    q = np.array(s_now.grasp_point, dtype=float)
    r = robo.move_to(q.tolist(), gripper=1, target_yaw=s_now.object_yaw + math.pi, step_clip=0.02 * s_now.world_scale, max_steps=4)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))