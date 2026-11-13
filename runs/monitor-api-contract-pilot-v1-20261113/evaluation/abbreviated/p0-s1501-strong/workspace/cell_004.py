def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    if current.steps_left < 25:
        return
    opened = robo.set_gripper(False, steps=2)
    if opened.terminated or opened.truncated:
        return
    current = robo.state()
    if current.terminated or current.truncated:
        return
    target = np.array(current.grasp_point)
    aligned = robo.move_to(target.tolist(), gripper=1, target_yaw=current.object_yaw, tol=0.0005 * current.world_scale, step_clip=0.01 * current.world_scale, max_steps=4)
    if aligned.terminated or aligned.truncated:
        return
    closed = robo.set_gripper(True, steps=4)
    if closed.terminated or closed.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))