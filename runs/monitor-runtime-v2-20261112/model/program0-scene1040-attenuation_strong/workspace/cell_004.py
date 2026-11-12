def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or not s.holding:
        return
    budget = min(10, int(s.steps_left) - 8)
    if budget <= 0:
        return
    target = np.array(s.desired_goal) + np.array(s.tip_pos) - np.array(s.achieved_goal)
    if np.linalg.norm(np.array(s.desired_goal) - np.array(s.achieved_goal)) > 0.002 * s.world_scale:
        result = robo.move_to(target.tolist(), gripper=-1, step_clip=0.01 * s.world_scale, max_steps=budget)
        if result.terminated or result.truncated:
            return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))