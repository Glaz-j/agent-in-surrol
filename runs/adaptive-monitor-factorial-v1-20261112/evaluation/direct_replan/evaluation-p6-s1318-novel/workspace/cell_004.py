def ev_model_repair():
    s_now = robo.state()
    if s_now.terminated or s_now.truncated or s_now.holding:
        return
    reserve = 19
    available = int(s_now.steps_left) - reserve - 1
    if available < 5:
        return
    approach_steps = min(4, available - 3)
    r = robo.move_to(list(s_now.grasp_point), gripper=1, target_yaw=s_now.object_yaw, tol=0.001 * s_now.world_scale, max_steps=approach_steps)
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))