def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding or st.steps_left < 25:
        return
    opened = robo.set_gripper(False, steps=2)
    if opened.terminated or opened.truncated:
        return
    st = robo.state()
    if st.terminated or st.truncated or st.steps_left < 22:
        return
    aligned = robo.move_to(list(st.grasp_point), gripper=1, target_yaw=st.object_yaw, max_steps=3)
    if aligned.terminated or aligned.truncated:
        return
    closed = robo.set_gripper(True, steps=4)
    if closed.terminated or closed.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))