def ev_model_repair():
    q = robo.state()
    if q.terminated or q.truncated or q.holding:
        return
    if q.steps_left < 27:
        return
    r = robo.set_gripper(False, steps=1)
    if r.terminated or r.truncated:
        return
    q = robo.state()
    if q.terminated or q.truncated:
        return
    r = robo.move_to(list(q.grasp_point), gripper=1, target_yaw=q.object_yaw, step_clip=0.01 * q.world_scale, max_steps=2)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, steps=3)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))