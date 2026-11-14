def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    if current.steps_left < 23:
        return
    target = np.array(current.grasp_point, dtype=float)
    result = robo.move_to(target.tolist(), gripper=1, tol=0.001 * current.world_scale, max_steps=4)
    if result.terminated or result.truncated:
        return
    result = robo.set_gripper(True, steps=3)
    if result.terminated or result.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))