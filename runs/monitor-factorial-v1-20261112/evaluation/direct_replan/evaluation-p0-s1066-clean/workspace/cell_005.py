def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.success:
        return
    if not current.holding or current.steps_left <= 2:
        return
    target = np.array(current.tip_pos) + np.array(current.desired_goal) - np.array(current.achieved_goal)
    result = robo.move_to(target.tolist(), gripper=-1, arm=0, step_clip=0.004 * current.world_scale, tol=0.0002 * current.world_scale, max_steps=min(10, int(current.steps_left) - 2))
    if result.terminated or result.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))