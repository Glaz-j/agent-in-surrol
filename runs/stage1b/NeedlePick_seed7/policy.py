def run(robo):
    import math

    def dist(a, b):
        return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))

    s = robo.state()
    u = 0.01 * s.world_scale
    print("start: steps_left=%d tip=%s grasp=%s goal=%s" % (
        s.steps_left, s.tip_pos, s.grasp_point, s.desired_goal))

    # Pure reach task?
    if s.grasp_point is None:
        g = s.desired_goal
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3 * u)
        print("reach done")
        return

    g = s.grasp_point
    yaw = s.object_yaw

    # Phase 1: hover over grasp point and align yaw
    hover = [g[0], g[1], g[2] + 2.5 * u]
    m = robo.move_to(hover, gripper=1.0, target_yaw=yaw, step_clip=0.8 * u)
    print("hover: reached=%s yaw_reached=%s steps=%d" % (m.reached, m.yaw_reached, m.steps_used))
    if robo.done:
        return

    # Phase 2: slow descent to grasp point
    m = robo.move_to([g[0], g[1], g[2]], gripper=1.0, target_yaw=yaw, step_clip=0.3 * u)
    print("descend: reached=%s final_dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))
    if robo.done:
        return

    # Phase 3: close jaws
    grip = robo.set_gripper(True, steps=4)
    print("close: jaw_final=%.3f blocked=%s constraint=%s" % (
        grip.jaw_opening_final, grip.jaws_blocked, grip.grasp_constraint))
    if robo.done:
        return

    # Phase 4: lift straight up (must hold gripper closed)
    lift_z = g[2] + 3.5 * u
    m = robo.move_to([g[0], g[1], lift_z], gripper=-1.0)
    print("lift: reached=%s steps=%d" % (m.reached, m.steps_used))
    if robo.done:
        return

    st = robo.state()
    print("after lift: holding=%s goal_dist=%.4f" % (st.holding, st.goal_dist))

    # Retry once if grasp missed
    if not st.holding and st.steps_left > 18:
        print("grasp missed, retrying")
        robo.set_gripper(False, steps=3)
        if robo.done:
            return
        sy = robo.state().object_yaw
        gp = robo.state().grasp_point
        if gp is None:
            return
        m = robo.move_to([gp[0], gp[1], gp[2] + 2.5 * u], gripper=1.0,
                         target_yaw=sy, step_clip=0.8 * u)
        if robo.done:
            return
        m = robo.move_to([gp[0], gp[1], gp[2]], gripper=1.0,
                         target_yaw=sy, step_clip=0.3 * u)
        if robo.done:
            return
        grip = robo.set_gripper(True, steps=4)
        print("retry close: jaw_final=%.3f blocked=%s" % (
            grip.jaw_opening_final, grip.jaws_blocked))
        if robo.done:
            return
        m = robo.move_to([gp[0], gp[1], gp[2] + 3.5 * u], gripper=-1.0)
        print("retry lift: reached=%s" % m.reached)
        if robo.done:
            return
        st = robo.state()
        print("after retry lift: holding=%s" % st.holding)

    # Phase 5: translate high toward desired goal
    dg = robo.state().desired_goal
    high = g[2] + 3.5 * u
    m = robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    print("translate: reached=%s steps=%d" % (m.reached, m.steps_used))
    if robo.done:
        return

    # Phase 6: descend to goal
    dg = robo.state().desired_goal
    m = robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    print("descend to goal: reached=%s final_dist=%.4f steps=%d" % (
        m.reached, m.final_dist, m.steps_used))
    if robo.done:
        return

    # Phase 7: release
    robo.set_gripper(False, steps=4)
    st = robo.state()
    print("release: goal_dist=%.4f holding=%s done=%s" % (
        st.goal_dist, st.holding, st.terminated))
