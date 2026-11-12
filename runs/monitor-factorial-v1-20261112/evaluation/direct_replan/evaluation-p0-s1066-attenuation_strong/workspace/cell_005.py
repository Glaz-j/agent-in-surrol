def ev_model_repair():
    s = robo.state(arm=0)
    if s.terminated or s.truncated or s.success:
        return
    budget = min(8, int(s.steps_left) - 1)
    if budget <= 0 or not s.holding:
        return
    target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
    robo.move_to(target.tolist(), gripper=-1, arm=0, step_clip=0.004 * s.world_scale, max_steps=budget)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))