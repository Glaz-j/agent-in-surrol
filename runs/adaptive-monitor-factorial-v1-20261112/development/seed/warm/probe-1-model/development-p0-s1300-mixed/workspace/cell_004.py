def ev_model_repair():
    q = robo.state()
    if q.terminated or q.truncated or q.steps_left < 10:
        return
    left = q.steps_left
    scale = q.world_scale
    if not q.holding:
        p = np.array(q.grasp_point, dtype=float)
        r = robo.move_to(p.tolist(), gripper=1, target_yaw=q.object_yaw, step_clip=0.05 * scale, tol=0.0006 * scale, max_steps=min(5, left - 8))
        left -= r.steps_used
        if r.terminated or r.truncated:
            return
        if r.final_dist > 0.002 * scale:
            return
        c = robo.set_gripper(True, steps=4)
        left -= c.steps_used
        if c.terminated or c.truncated or not c.grasp_constraint:
            return
    if left > 5:
        approach = np.array(q.desired_goal, dtype=float)
        approach[2] += 0.004 * scale
        r = robo.move_to(approach.tolist(), gripper=-1, step_clip=0.05 * scale, tol=0.001 * scale, max_steps=min(6, left - 5))
        if r.terminated or r.truncated:
            return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))