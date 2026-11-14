def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding:
        return
    budget = min(6, max(0, int(st.steps_left) - 22))
    if budget < 5:
        return
    target = np.array(st.grasp_point, dtype=float)
    r = robo.set_gripper(False, steps=1)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(target.tolist(), gripper=1, target_yaw=st.object_yaw, max_steps=2)
    if r.terminated or r.truncated:
        return
    remaining = budget - 1 - int(r.steps_used)
    if remaining > 0:
        r = robo.set_gripper(True, steps=min(3, remaining))
        if r.terminated or r.truncated:
            return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))