def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding or st.steps_left < 16:
        return
    out = robo.set_gripper(False, steps=2)
    if out.terminated or out.truncated:
        return
    st = robo.state()
    if st.terminated or st.truncated:
        return
    out = robo.move_to(list(st.grasp_point), gripper=1, target_yaw=st.object_yaw, max_steps=6, tol=0.0004 * st.world_scale)
    if out.terminated or out.truncated:
        return
    out = robo.set_gripper(True, steps=4)
    if out.terminated or out.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))