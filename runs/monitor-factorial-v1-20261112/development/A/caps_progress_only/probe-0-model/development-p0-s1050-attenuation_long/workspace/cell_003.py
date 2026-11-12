def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    if current.steps_left < 34:
        return
    unit = 0.01 * current.world_scale
    approach = np.array(current.grasp_point, dtype=float)
    approach[2] += 0.5 * unit
    if float(current.tip_pos[2]) > float(approach[2]) + 0.2 * unit:
        result = robo.move_to(approach.tolist(), gripper=1, target_yaw=current.object_yaw, step_clip=unit, tol=0.1 * unit, max_steps=4)
        if result.terminated or result.truncated:
            return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))