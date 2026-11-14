def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    reserve = 9
    available = int(current.steps_left) - reserve
    if available < 4:
        return
    target = np.array(current.grasp_point, dtype=float)
    descent = robo.move_to(target.tolist(), gripper=1, target_yaw=current.object_yaw, step_clip=0.05 * current.world_scale, tol=0.0008 * current.world_scale, max_steps=min(6, available - 3))
    if descent.terminated or descent.truncated:
        return
    if descent.final_dist <= 0.0016 * current.world_scale:
        closed = robo.set_gripper(True, steps=3)
        if closed.terminated or closed.truncated:
            return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))