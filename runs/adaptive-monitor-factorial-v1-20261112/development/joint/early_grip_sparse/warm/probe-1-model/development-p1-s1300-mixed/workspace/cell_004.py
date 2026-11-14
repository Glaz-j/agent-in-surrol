def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 23:
        return
    target = np.array(s.grasp_point, dtype=float)
    a = robo.move_to(target.tolist(), gripper=1, target_yaw=s.object_yaw + math.pi, step_clip=0.02 * s.world_scale, tol=0.001 * s.world_scale, max_steps=5)
    if a.terminated or a.truncated:
        return
    if a.reached or a.final_dist < 0.008 * s.world_scale:
        robo.set_gripper(True, steps=4)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))