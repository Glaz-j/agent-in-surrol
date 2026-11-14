def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding:
        return
    if st.steps_left < 19:
        return
    target = np.array(st.grasp_point, dtype=float)
    move = robo.move_to(target.tolist(), gripper=1, arm=0, step_clip=0.02 * st.world_scale, tol=0.0006 * st.world_scale, max_steps=min(6, int(st.steps_left) - 18))
    if move.terminated or move.truncated:
        return
    if move.final_dist > 0.003 * st.world_scale:
        return
    robo.set_gripper(True, arm=0, steps=4)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))