def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding:
        return
    if st.steps_left < 22:
        return
    r = robo.set_gripper(True, steps=2)
    if r.terminated or r.truncated:
        return
    st = robo.state()
    if st.terminated or st.truncated or st.holding:
        return
    if st.steps_left < 26:
        return
    point = np.array(st.grasp_point, dtype=float)
    yaw = st.object_yaw
    r = robo.set_gripper(False, steps=2)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(point.tolist(), gripper=1, target_yaw=yaw, max_steps=3)
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))