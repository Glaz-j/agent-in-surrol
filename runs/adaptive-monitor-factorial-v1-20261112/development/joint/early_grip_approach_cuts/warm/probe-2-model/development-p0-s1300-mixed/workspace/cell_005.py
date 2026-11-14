def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding:
        return
    budget = int(st.steps_left)
    if budget < 7:
        return
    p = np.array(st.grasp_point, dtype=float)
    r = robo.move_to(p.tolist(), gripper=1, target_yaw=st.object_yaw, step_clip=0.01 * st.world_scale, tol=0.001 * st.world_scale, max_steps=min(4, budget - 3))
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))