def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    reserve = 16
    available = int(current.steps_left) - reserve - 4 - 1
    if available < 1:
        return
    motion = robo.move_to(list(current.grasp_point), gripper=1, target_yaw=current.object_yaw, step_clip=0.02 * current.world_scale, tol=0.001 * current.world_scale, max_steps=min(5, available))
    if motion.terminated or motion.truncated:
        return
    closed = robo.set_gripper(True, steps=4)
    if closed.terminated or closed.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))