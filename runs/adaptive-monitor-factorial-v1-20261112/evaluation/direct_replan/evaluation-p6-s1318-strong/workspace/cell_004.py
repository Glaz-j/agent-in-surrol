def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding:
        return
    if st.steps_left < 23:
        return
    res = robo.set_gripper(False, steps=2)
    if res.terminated or res.truncated:
        return
    st = robo.state()
    if st.terminated or st.truncated:
        return
    target = np.array(st.grasp_point, dtype=float)
    target[2] -= 0.001 * st.world_scale
    res = robo.move_to(target.tolist(), gripper=1, target_yaw=st.object_yaw, max_steps=2)
    if res.terminated or res.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))