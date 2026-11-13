def ev_model_repair():
    s_now = robo.state()
    if s_now.terminated or s_now.truncated or s_now.holding:
        return
    if s_now.grasp_point is None or s_now.steps_left < 24:
        return
    tip_now = np.array(s_now.tip_pos, dtype=float)
    grasp_now = np.array(s_now.grasp_point, dtype=float)
    if np.linalg.norm(tip_now - grasp_now) <= 0.004 * s_now.world_scale and s_now.jaw_opening < 0.35:
        tip_now[2] += 0.008 * s_now.world_scale
        robo.move_to(tip_now.tolist(), gripper=-1, step_clip=0.004 * s_now.world_scale, max_steps=2)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))