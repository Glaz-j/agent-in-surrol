def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left < 18:
        return
    scale = s.world_scale
    clip = 0.06 * scale
    if not s.holding:
        target = np.array(s.grasp_point, dtype=float)
        r = robo.move_to(target.tolist(), gripper=1, target_yaw=s.object_yaw + math.pi, step_clip=clip, tol=0.001 * scale, max_steps=5)
        if r.terminated or r.truncated or not r.reached:
            return
        r = robo.set_gripper(True, steps=4)
        if r.terminated or r.truncated:
            return
    s = robo.state()
    if s.terminated or s.truncated or not s.holding or s.steps_left < 12:
        return
    place = np.array(s.place_point, dtype=float)
    clearance = 0.018 * scale
    lift = np.array(s.tip_pos, dtype=float)
    lift[2] = max(lift[2], place[2] + clearance)
    r = robo.move_to(lift.tolist(), gripper=-1, step_clip=clip, max_steps=3)
    if r.terminated or r.truncated:
        return
    above = place.copy()
    above[2] += clearance
    r = robo.move_to(above.tolist(), gripper=-1, step_clip=clip, max_steps=5)
    if r.terminated or r.truncated or not r.reached:
        return
    r = robo.move_to(place.tolist(), gripper=-1, step_clip=clip, tol=0.0015 * scale, max_steps=3)
    if r.terminated or r.truncated or not r.reached:
        return
    robo.set_gripper(False, steps=4)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))