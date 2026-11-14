def ev_model_repair():
    q = robo.state()
    if q.terminated or q.truncated or q.holding:
        return
    if q.steps_left < 6:
        return
    r = robo.move_to(list(q.grasp_point), gripper=1, target_yaw=q.object_yaw, step_clip=0.02 * q.world_scale, tol=0.001 * q.world_scale, max_steps=2)
    if r.terminated or r.truncated:
        return
    robo.set_gripper(True, steps=2)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))