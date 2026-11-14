def ev_model_repair():
    s = robo.state()
    if s.terminated or s.truncated or s.holding:
        return
    reserve = 20
    available = int(s.steps_left) - reserve
    if available < 4:
        return
    m = robo.move_to(list(s.grasp_point), gripper=1, target_yaw=s.object_yaw + math.pi, step_clip=0.02 * s.world_scale, tol=0.001 * s.world_scale, max_steps=min(5, available - 3))
    if m.terminated or m.truncated:
        return
    if m.final_dist <= 0.004 * s.world_scale:
        robo.set_gripper(True, steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))