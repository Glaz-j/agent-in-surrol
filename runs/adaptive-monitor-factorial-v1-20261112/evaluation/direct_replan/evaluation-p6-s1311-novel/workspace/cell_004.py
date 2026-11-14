def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding:
        return
    if st.steps_left < 20:
        return
    point = np.array(st.grasp_point, dtype=float)
    move = robo.move_to(point.tolist(), gripper=1, target_yaw=st.object_yaw, step_clip=0.02 * st.world_scale, tol=0.001 * st.world_scale, max_steps=3)
    if move.terminated or move.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))