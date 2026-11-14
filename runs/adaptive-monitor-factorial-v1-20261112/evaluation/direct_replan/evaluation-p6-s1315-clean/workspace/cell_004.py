def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    if current.steps_left < 26:
        return
    opened = robo.set_gripper(False, steps=2)
    if opened.terminated or opened.truncated:
        return
    current = robo.state()
    if current.terminated or current.truncated:
        return
    budget = min(4, int(current.steps_left) - 22)
    if budget < 1:
        return
    target = np.array(current.grasp_point, dtype=float)
    aligned = robo.move_to(target.tolist(), gripper=1, target_yaw=current.object_yaw, max_steps=budget)
    if aligned.terminated or aligned.truncated:
        return
    robo.set_gripper(True, steps=4)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))