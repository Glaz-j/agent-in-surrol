def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding:
        return
    remaining = int(st.steps_left)
    if remaining < 25:
        return
    target = np.array(st.grasp_point, dtype=float)
    move = robo.move_to(target.tolist(), gripper=1, step_clip=0.04 * st.world_scale, tol=0.001 * st.world_scale, max_steps=4)
    if move.terminated or move.truncated:
        return
    if np.linalg.norm(np.array(move.final_xyz) - target) <= 0.004 * st.world_scale:
        robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))