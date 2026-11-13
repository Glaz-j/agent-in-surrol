def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    if current.grasp_point is None:
        return
    point = list(current.grasp_point)
    angle = current.object_yaw
    if angle is not None:
        angle = current.tip_euler[2] + ((angle - current.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
    move = robo.move_to(point, gripper=1, target_yaw=angle, step_clip=0.01 * current.world_scale, max_steps=6)
    if move.terminated or move.truncated:
        return
    if move.reached or move.final_dist < 0.001 * current.world_scale:
        robo.set_gripper(True, steps=4)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))