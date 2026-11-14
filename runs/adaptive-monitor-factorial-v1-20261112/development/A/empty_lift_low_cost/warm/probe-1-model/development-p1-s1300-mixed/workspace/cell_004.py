def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    reserve = 16
    available = int(s.steps_left) - reserve
    if available < 5:
        return
    target = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(target.tolist(), gripper=1, target_yaw=s.object_yaw + math.pi, step_clip=0.025 * s.world_scale, tol=0.001 * s.world_scale, max_steps=min(5, available - 3))
    if r.terminated or r.truncated:
        return
    if np.linalg.norm(np.array(r.final_xyz) - target) <= 0.002 * s.world_scale:
        robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))