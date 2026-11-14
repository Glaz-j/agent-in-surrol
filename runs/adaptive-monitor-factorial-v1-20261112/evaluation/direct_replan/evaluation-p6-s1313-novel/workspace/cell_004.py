def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    available = int(current.steps_left)
    if available < 23:
        return
    target = np.array(current.grasp_point, dtype=float)
    move = robo.move_to(target.tolist(), gripper=1, arm=0, tol=0.005, max_steps=min(4, available - 22))
    if move.terminated or move.truncated:
        return
    if move.final_dist <= 0.012:
        robo.set_gripper(True, arm=0, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))