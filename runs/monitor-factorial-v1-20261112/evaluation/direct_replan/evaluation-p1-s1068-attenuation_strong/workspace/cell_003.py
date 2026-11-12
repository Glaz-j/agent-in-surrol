def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left < 15:
        return
    scale = s.world_scale
    budget = s.steps_left
    if not s.holding:
        grasp = np.array(s.grasp_point, dtype=float)
        result = robo.move_to(grasp.tolist(), gripper=1, target_yaw=s.object_yaw + math.pi, step_clip=0.025 * scale, tol=0.001 * scale, max_steps=min(6, budget - 12))
        budget -= result.steps_used
        if result.terminated or result.truncated or not result.reached:
            return
        result = robo.set_gripper(True, steps=3)
        budget -= result.steps_used
        if result.terminated or result.truncated:
            return
        s = robo.state()
        budget = s.steps_left
        if s.terminated or s.truncated or not s.holding:
            return
    if budget < 12:
        return
    place = np.array(s.place_point, dtype=float)
    tip = np.array(s.tip_pos, dtype=float)
    clearance = max(tip[2], place[2]) + 0.02 * scale
    result = robo.move_to([tip[0], tip[1], clearance], gripper=-1, step_clip=0.03 * scale, max_steps=min(4, budget - 9))
    budget -= result.steps_used
    if result.terminated or result.truncated:
        return
    result = robo.move_to([place[0], place[1], clearance], gripper=-1, step_clip=0.04 * scale, tol=0.001 * scale, max_steps=min(13, budget - 8))
    budget -= result.steps_used
    if result.terminated or result.truncated or not result.reached:
        return
    result = robo.move_to(place.tolist(), gripper=-1, step_clip=0.025 * scale, tol=0.001 * scale, max_steps=min(5, budget - 4))
    budget -= result.steps_used
    if result.terminated or result.truncated or not result.reached:
        return
    if budget >= 4:
        robo.set_gripper(False, steps=min(4, budget - 1))
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))