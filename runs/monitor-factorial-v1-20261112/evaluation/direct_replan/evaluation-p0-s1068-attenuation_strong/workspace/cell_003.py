def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    available = int(current.steps_left) - 31
    if available <= 0:
        return
    target = np.array(current.grasp_point, dtype=float)
    target[2] += 0.001 * current.world_scale
    robo.move_to(target.tolist(), gripper=1, arm=0, target_yaw=current.object_yaw, step_clip=0.02 * current.world_scale, max_steps=min(4, available))
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))