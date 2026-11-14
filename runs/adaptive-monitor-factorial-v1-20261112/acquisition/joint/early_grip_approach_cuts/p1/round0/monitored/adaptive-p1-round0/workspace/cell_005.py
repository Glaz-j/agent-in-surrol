def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.success:
        return
    if s.steps_left < 16:
        return
    scale = s.world_scale
    if not s.holding:
        r = robo.move_to(list(s.grasp_point), gripper=1, target_yaw=s.object_yaw + math.pi, step_clip=1.0, tol=0.001 * scale, max_steps=4)
        if r.terminated or r.truncated:
            return
        r = robo.set_gripper(True, steps=3)
        if r.terminated or r.truncated:
            return
        s = robo.state()
        if s.terminated or s.truncated or not s.holding:
            return
    if s.steps_left < 12:
        return
    tip = np.array(s.tip_pos)
    destination = np.array(s.desired_goal) + tip - np.array(s.achieved_goal)
    clearance = max(float(tip[2]), float(destination[2])) + 0.016 * scale
    r = robo.move_to([float(tip[0]), float(tip[1]), clearance], gripper=-1, step_clip=1.0, tol=0.002 * scale, max_steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.move_to([float(destination[0]), float(destination[1]), clearance], gripper=-1, step_clip=1.0, tol=0.001 * scale, max_steps=5)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(destination.tolist(), gripper=-1, step_clip=1.0, tol=0.001 * scale, max_steps=4)
    if r.terminated or r.truncated:
        return
    robo.set_gripper(False, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))