def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("NeedleReach start: tip=%s goal=%s dist=%.4f steps_left=%d" % (
        s.tip_pos, s.desired_goal, s.goal_dist, s.steps_left))

    gx, gy, gz = s.desired_goal

    # Hover above the goal, then descend onto it.
    hover = [gx, gy, gz + 2.5 * u]
    m1 = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u)
    print("hover reached=%s dist=%.4f" % (m1.reached, m1.final_dist))

    m2 = robo.move_to([gx, gy, gz], gripper=1.0, step_clip=0.4 * u)
    print("descend reached=%s dist=%.4f" % (m2.reached, m2.final_dist))

    if not m2.reached:
        # one more nudge, slow
        m3 = robo.move_to([gx, gy, gz], gripper=1.0, step_clip=0.3 * u)
        print("nudge reached=%s dist=%.4f" % (m3.reached, m3.final_dist))

    s = robo.state()
    print("end: goal_dist=%.4f success=%s" % (s.goal_dist, s.success))
