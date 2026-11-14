def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.steps_left < 10:
        return
    remaining = st.steps_left
    if not st.holding:
        contact = np.array(st.grasp_point, dtype=float)
        descent = robo.move_to(contact.tolist(), gripper=1, target_yaw=st.object_yaw, step_clip=0.04 * st.world_scale, tol=0.0008 * st.world_scale, max_steps=min(6, remaining - 7))
        remaining -= descent.steps_used
        if descent.terminated or descent.truncated:
            return
        if descent.final_dist > 0.002 * st.world_scale:
            return
        grip = robo.set_gripper(True, steps=3)
        remaining -= grip.steps_used
        if grip.terminated or grip.truncated:
            return
        if not grip.grasp_constraint:
            return
    st = robo.state()
    if st.terminated or st.truncated or not st.holding:
        return
    budget = min(5, st.steps_left - 5)
    if budget <= 0:
        return
    tip = np.array(st.tip_pos, dtype=float)
    achieved = np.array(st.achieved_goal, dtype=float)
    target = np.array(st.desired_goal, dtype=float) + tip - achieved
    vector = target - tip
    distance = float(np.linalg.norm(vector))
    if distance > 0.006 * st.world_scale:
        approach = target - vector / distance * (0.006 * st.world_scale)
        motion = robo.move_to(approach.tolist(), gripper=-1, step_clip=0.04 * st.world_scale, tol=0.001 * st.world_scale, max_steps=budget)
        if motion.terminated or motion.truncated:
            return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))