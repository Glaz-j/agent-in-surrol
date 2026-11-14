def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.steps_left < 12:
        return
    if not st.holding:
        p = np.array(st.grasp_point, dtype=float)
        m = robo.move_to(p.tolist(), gripper=1, target_yaw=st.object_yaw, step_clip=0.1 * st.world_scale, tol=0.0008 * st.world_scale, max_steps=min(6, st.steps_left - 10))
        if m.terminated or m.truncated:
            return
        if m.final_dist > 0.002 * st.world_scale:
            return
        c = robo.set_gripper(True, steps=4)
        if c.terminated or c.truncated:
            return
        st = robo.state()
        if st.terminated or st.truncated or not st.holding:
            return
    if st.steps_left > 4:
        target = np.array(st.desired_goal, dtype=float) - (np.array(st.achieved_goal, dtype=float) - np.array(st.tip_pos, dtype=float))
        target[2] += 0.002 * st.world_scale
        m = robo.move_to(target.tolist(), gripper=-1, step_clip=0.1 * st.world_scale, tol=0.001 * st.world_scale, max_steps=min(5, st.steps_left - 4))
        if m.terminated or m.truncated:
            return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))