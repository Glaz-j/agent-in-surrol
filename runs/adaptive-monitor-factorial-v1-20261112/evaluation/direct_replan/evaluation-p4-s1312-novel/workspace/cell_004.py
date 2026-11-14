def ev_model_repair():
    s_now = robo.state()
    if s_now.terminated or s_now.truncated or s_now.holding:
        return
    budget = int(s_now.steps_left)
    if budget < 14:
        return
    pickup = np.array(s_now.grasp_point, dtype=float)
    descend = robo.move_to(pickup.tolist(), gripper=1, target_yaw=s_now.object_yaw, step_clip=0.05 * s_now.world_scale, tol=0.0002 * s_now.world_scale, max_steps=min(5, budget - 12))
    if descend.terminated or descend.truncated:
        return
    closed = robo.set_gripper(True, steps=3)
    if closed.terminated or closed.truncated:
        return
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))