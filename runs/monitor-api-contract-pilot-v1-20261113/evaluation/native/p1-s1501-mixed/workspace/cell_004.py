def ev_model_repair():
    s_now = robo.state()
    if s_now.terminated or s_now.truncated or s_now.holding:
        return
    contact = s_now.grasp_point
    if contact is None:
        return
    approach = robo.move_to(list(contact), gripper=1, step_clip=0.01 * s_now.world_scale, max_steps=4)
    if approach.terminated or approach.truncated:
        return
    if approach.reached:
        robo.set_gripper(True, steps=3)

ev_before = pl_clock[0]
ev_model_repair()
ev_after = pl_observe(ev_arm[0])
ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)
print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))