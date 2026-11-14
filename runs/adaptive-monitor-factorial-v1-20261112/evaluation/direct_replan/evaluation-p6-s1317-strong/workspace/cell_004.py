def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    available = int(current.steps_left) - 19
    if available < 4:
        return
    opened = robo.set_gripper(False, steps=min(2, available - 3))
    if opened.terminated or opened.truncated:
        return
    available -= opened.steps_used
    aligned = robo.move_to(list(current.grasp_point), gripper=1, target_yaw=current.object_yaw, step_clip=0.01 * current.world_scale, max_steps=min(2, available - 2))
    if aligned.terminated or aligned.truncated:
        return
    available -= aligned.steps_used
    if available > 0:
        robo.set_gripper(True, steps=min(3, available))
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))