import math

def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("init: tip=%s grasp=%s desired=%s steps_left=%d" % (
        s.tip_pos, s.grasp_point, s.desired_goal, s.steps_left))

    if s.grasp_point is None:
        # pure reach
        g = s.desired_goal
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3 * u)
        return

    g = s.grasp_point
    yaw = s.object_yaw if s.object_yaw is not None else 0.0

    # Phase 1: hover above the grasp point
    hover = [g[0], g[1], g[2] + 2.5 * u]
    m = robo.move_to(hover, gripper=1.0, target_yaw=yaw, step_clip=0.8 * u)
    print("hover: reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))

    # Phase 2: slow descent to grasp point
    m = robo.move_to([g[0], g[1], g[2]], gripper=1.0, target_yaw=yaw, step_clip=0.3 * u)
    print("descend: reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))

    # Phase 3: close jaws
    grip = robo.set_gripper(True, steps=4)
    print("close: jaw_final=%.3f blocked=%s steps=%d" % (
        grip.jaw_opening_final, grip.jaws_blocked, grip.steps_used))

    # Phase 4: lift straight up, gripper held closed
    high = g[2] + 3.5 * u
    m = robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.4 * u)
    print("lift: reached=%s dist=%.4f" % (m.reached, m.final_dist))

    st = robo.state()
    if not st.holding:
        # one retry
        print("lift failed holding=%s, retrying" % st.holding)
        st = robo.state()
        if st.steps_left < 15:
            print("not enough steps to retry, abort")
            return
        gg = st.grasp_point if st.grasp_point is not None else g
        yy = st.object_yaw if st.object_yaw is not None else yaw
        robo.set_gripper(False, steps=3)
        robo.move_to([gg[0], gg[1], gg[2] + 2.0 * u], gripper=1.0,
                     target_yaw=yy, step_clip=0.8 * u)
        robo.move_to([gg[0], gg[1], gg[2]], gripper=1.0, target_yaw=yy, step_clip=0.3 * u)
        robo.set_gripper(True, steps=4)
        high = gg[2] + 3.5 * u
        robo.move_to([gg[0], gg[1], high], gripper=-1.0, step_clip=0.4 * u)
        st = robo.state()
        if not st.holding:
            print("retry failed, returning")
            return

    print("holding confirmed, transporting")

    # Phase 5: translate high to above goal
    d = robo.state().desired_goal
    m = robo.move_to([d[0], d[1], high], gripper=-1.0, step_clip=0.8 * u)
    print("translate: reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))

    st = robo.state()
    if st.terminated:
        return

    # Phase 6: descend onto goal
    d = st.desired_goal
    m = robo.move_to([d[0], d[1], d[2]], gripper=-1.0, step_clip=0.4 * u)
    print("final descend: reached=%s dist=%.4f" % (m.reached, m.final_dist))

    st = robo.state()
    if st.terminated:
        return

    # Phase 7: release
    try:
        robo.set_gripper(False, steps=4)
        print("released")
    except Exception as e:
        print("release skipped: %s" % e)
