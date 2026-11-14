def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left < 8:
        return
    scale = s.world_scale
    if not s.holding:
        r = robo.move_to(list(s.grasp_point), gripper=1, target_yaw=s.object_yaw, step_clip=0.05 * scale, tol=0.001 * scale, max_steps=min(5, s.steps_left - 7))
        if r.terminated or r.truncated:
            return
        c = robo.set_gripper(True, steps=4)
        if c.terminated or c.truncated:
            return
        s = robo.state()
        if s.terminated or s.truncated or not s.holding:
            return
    if s.steps_left <= 3:
        return
    target = np.array(s.desired_goal) + np.array(s.tip_pos) - np.array(s.achieved_goal)
    r = robo.move_to(target.tolist(), gripper=-1, step_clip=0.06 * scale, tol=0.001 * scale, max_steps=min(5, s.steps_left - 3))
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))