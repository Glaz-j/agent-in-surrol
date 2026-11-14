def ev_model_repair():
    s_now = robo.state()
    if s_now.terminated or s_now.truncated or s_now.holding:
        return
    budget = int(s_now.steps_left)
    if budget < 22:
        return
    target = np.array(s_now.grasp_point, dtype=float)
    approach = robo.move_to(target.tolist(), gripper=1, target_yaw=s_now.object_yaw, tol=0.002 * s_now.world_scale, max_steps=3)
    if approach.terminated or approach.truncated:
        return
    if approach.final_dist <= 0.004 * s_now.world_scale:
        robo.set_gripper(True, steps=2)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))