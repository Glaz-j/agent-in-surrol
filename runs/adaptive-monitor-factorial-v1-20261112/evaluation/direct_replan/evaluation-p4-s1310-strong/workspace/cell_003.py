def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    available = min(5, int(current.steps_left) - 30)
    if available <= 0:
        return
    approach = np.array(current.grasp_point, dtype=float)
    approach[2] += 0.004 * current.world_scale
    if np.linalg.norm(np.array(current.tip_pos) - approach) > 0.001 * current.world_scale:
        result = robo.move_to(approach.tolist(), gripper=1, target_yaw=current.object_yaw, step_clip=0.01 * current.world_scale, tol=0.001 * current.world_scale, max_steps=available)
        if result.terminated or result.truncated:
            return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))