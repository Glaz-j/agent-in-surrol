def ev_model_repair():
    s = robo.state(arm=1)
    if s.terminated or s.truncated or s.steps_left < 24:
        return
    restore = np.array(s.tip_pos, dtype=float)
    if not s.holding:
        grasp = np.array(s.grasp_point, dtype=float)
        r = robo.move_to(grasp.tolist(), 1, arm=1, target_yaw=s.object_yaw, step_clip=0.10, max_steps=4)
        if r.terminated or r.truncated:
            return
        if r.final_dist > 0.018:
            r = robo.move_to(grasp.tolist(), 1, arm=1, step_clip=0.05, max_steps=2)
            if r.terminated or r.truncated:
                return
        r = robo.set_gripper(True, arm=1, steps=2)
        if r.terminated or r.truncated:
            return
        s = robo.state(arm=1)
        if s.terminated or s.truncated or not s.holding:
            return
        if s.steps_left > 18:
            robo.move_to(restore.tolist(), -1, arm=1, step_clip=0.10, max_steps=3)
ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))