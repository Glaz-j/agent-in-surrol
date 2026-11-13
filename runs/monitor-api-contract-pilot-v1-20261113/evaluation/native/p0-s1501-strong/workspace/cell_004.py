def ev_model_repair():
    current = robo.state()
    if current.terminated or current.truncated or current.holding:
        return
    if current.grasp_point is None:
        return
    tip = np.array(current.tip_pos)
    grasp = np.array(current.grasp_point)
    if np.linalg.norm(tip - grasp) <= 0.003 * current.world_scale and current.jaw_opening < 0.35:
        target = tip.copy()
        target[2] += 0.006 * current.world_scale
        robo.move_to(target.tolist(), gripper=-1, max_steps=4)

ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))