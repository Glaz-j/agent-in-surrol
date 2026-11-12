def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding or st.steps_left < 35:
        return
    p = np.array(st.grasp_point, dtype=float)
    tip = np.array(st.tip_pos, dtype=float)
    clearance = 0.008 * st.world_scale
    if np.linalg.norm(tip[:2] - p[:2]) > 0.01 * st.world_scale or tip[2] <= p[2] + clearance:
        return
    p[2] += clearance
    result = robo.move_to(p.tolist(), gripper=1, target_yaw=st.object_yaw, step_clip=0.01 * st.world_scale, max_steps=3)
    if result.terminated or result.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))