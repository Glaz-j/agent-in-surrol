def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    budget = int(s.steps_left)
    if budget < 24:
        return
    grasp = np.array(s.grasp_point, dtype=float)
    r = robo.move_to(grasp.tolist(), gripper=1, target_yaw=s.object_yaw + math.pi, step_clip=0.04 * s.world_scale, tol=0.0015 * s.world_scale, max_steps=min(6, budget - 23))
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))