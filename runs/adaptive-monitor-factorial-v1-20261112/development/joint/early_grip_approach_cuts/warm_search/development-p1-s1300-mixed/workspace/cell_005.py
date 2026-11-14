def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    budget = int(s.steps_left)
    if budget < 24:
        return
    target = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(target.tolist(), gripper=1, step_clip=0.05 * s.world_scale, tol=0.001 * s.world_scale, max_steps=min(5, budget - 22))
    if r.terminated or r.truncated:
        return
    if r.final_dist <= 0.008 * s.world_scale:
        robo.set_gripper(True, steps=4)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))