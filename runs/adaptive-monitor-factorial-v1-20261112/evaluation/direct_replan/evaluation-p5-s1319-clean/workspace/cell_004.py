def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    if s.steps_left < 22:
        return
    r = robo.set_gripper(False, steps=2)
    if r.terminated or r.truncated:
        return
    s = robo.state()
    if s.terminated or s.truncated:
        return
    yaw = float(s.object_yaw)
    current_yaw = float(s.tip_euler[2])
    yaw = current_yaw + (yaw - current_yaw + math.pi / 2) % math.pi - math.pi / 2
    r = robo.move_to(list(s.grasp_point), gripper=1, target_yaw=yaw, step_clip=0.01 * s.world_scale, max_steps=min(8, max(1, s.steps_left - 19)))
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, steps=4)
    if r.terminated or r.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))