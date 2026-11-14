def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    budget = int(current.steps_left)
    if budget < 19:
        return
    target = np.array(current.grasp_point, dtype=float)
    move = robo.move_to(target.tolist(), gripper=1, target_yaw=current.object_yaw, tol=0.001 * current.world_scale, step_clip=0.01 * current.world_scale, max_steps=min(6, budget - 17))
    if move.terminated or move.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))