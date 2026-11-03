def phase_grasp():
    s = robo.state()
    u = 0.01 * s.world_scale
    g = tuple(s.grasp_point)
    yaw_t = s.object_yaw + math.pi
    hover = [g[0], g[1], g[2] + 2.5*u]
    lift  = [g[0], g[1], g[2] + 3.5*u]

    m1 = robo.move_to(hover, 1.0, target_yaw=yaw_t, step_clip=1.0*u, max_steps=16)
    print("A hover: reached=%s dist=%.4f steps=%d yaw_ok=%s yaw_err=%.3f term=%s" %
          (m1.reached, m1.final_dist, m1.steps_used, m1.angle_reached, m1.angle_error, m1.terminated))
    if m1.terminated or m1.truncated or robo.done:
        return False
    if not m1.reached:
        ss = robo.state()
        print("  hover STALLED at", ss.tip_pos, "left", ss.steps_left)
        return False

    m2 = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=yaw_t, step_clip=0.4*u, max_steps=12)
    print("B descend: reached=%s dist=%.4f steps=%d yaw_ok=%s term=%s" %
          (m2.reached, m2.final_dist, m2.steps_used, m2.angle_reached, m2.terminated))
    if m2.terminated or m2.truncated or robo.done:
        return False

    gr = robo.set_gripper(True, steps=4)
    print("C close: jaw %.3f -> %.3f blocked=%s constraint=%s steps=%d" %
          (gr.jaw_opening_start, gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint, gr.steps_used))
    if gr.terminated or gr.truncated or robo.done:
        return False

    m3 = robo.move_to(lift, -1.0, step_clip=0.8*u, max_steps=10)
    ss = robo.state()
    print("D lift: reached=%s steps=%d holding=%s left=%d term=%s" %
          (m3.reached, m3.steps_used, ss.holding, ss.steps_left, m3.terminated))
    print("   obj_base", ss.achieved_goal, "tip", ss.tip_pos, "goal_dist", round(ss.goal_dist,4))
    return ss.holding

ok = phase_grasp()
print("GRASP_OK", ok, "| step now", robo.state().step, "| left", robo.state().steps_left)