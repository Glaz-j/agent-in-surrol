def ev_model_repair():
    st = robo.state()
    if st.terminated or st.truncated or st.holding:
        return
    remaining = int(st.steps_left)
    if remaining < 10:
        return
    pickup = np.array(st.grasp_point, dtype=float)
    move = robo.move_to(pickup.tolist(), gripper=1, step_clip=0.1 * st.world_scale, tol=0.0004 * st.world_scale, max_steps=min(7, remaining - 9))
    if move.terminated or move.truncated:
        return
    if np.linalg.norm(np.array(move.final_xyz) - pickup) > 0.0015 * st.world_scale:
        return
    closed = robo.set_gripper(True, steps=2)
    if closed.terminated or closed.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))