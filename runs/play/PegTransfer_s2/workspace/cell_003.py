def phase_carry():
    s = robo.state()
    u = 0.01 * s.world_scale
    d = list(s.desired_goal)
    tip = list(s.tip_pos)
    obj = list(s.achieved_goal)
    off = (tip[0]-obj[0], tip[1]-obj[1])          # tip - object xy offset (rigid while holding)
    carry = [d[0]+off[0], d[1]+off[1], tip[2]]
    print("carry target", [round(v,4) for v in carry], "| off", [round(v,4) for v in off])

    m = robo.move_to(carry, -1.0, step_clip=0.8*u, max_steps=14)
    print("E carry: reached=%s dist=%.4f steps=%d term=%s" % (m.reached, m.final_dist, m.steps_used, m.terminated))
    if m.terminated or m.truncated or robo.done:
        return True

    s = robo.state()
    obj = list(s.achieved_goal)
    err = (d[0]-obj[0], d[1]-obj[1])
    print("   obj_base", [round(v,4) for v in obj], "| err_xy", [round(v,4) for v in err], "| left", s.steps_left)
    if max(abs(err[0]), abs(err[1])) > 0.004:
        tip = list(s.tip_pos)
        m2 = robo.move_to([tip[0]+err[0], tip[1]+err[1], tip[2]], -1.0, step_clip=0.4*u, max_steps=6)
        s = robo.state()
        print("F correct: reached=%s steps=%d obj_base=%s" % (m2.reached, m2.steps_used, s.achieved_goal))
        if m2.terminated or m2.truncated or robo.done:
            return True

    gr = robo.set_gripper(False, steps=6)
    s = robo.state()
    print("G release: jaw %.3f->%.3f steps=%d obj=%s goal_dist=%.4f success=%s term=%s left=%d" % (
        gr.jaw_opening_start, gr.jaw_opening_final, gr.steps_used,
        s.achieved_goal, s.goal_dist, s.success, s.terminated, s.steps_left))
    return s.success

won = phase_carry()
print("SUCCESS_NOW", won, "| robo.done", robo.done, "| step", robo.state().step, "| left", robo.state().steps_left)
print("final state:", robo.state())