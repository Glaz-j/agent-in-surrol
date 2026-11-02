import math

def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    g = s.grasp_point
    dg = s.desired_goal

    print("start step=%d left=%d tip=%s grasp=%s goal=%s" % (
        s.step, s.steps_left, s.tip_pos, g, dg))

    # Pure reach task safety
    if g is None:
        robo.move_to([dg[0], dg[1], dg[2] + 2.5*u], gripper=1.0, step_clip=0.8*u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0, step_clip=0.3*u)
        return

    high = g[2] + 3.5*u

    # Phase 1: hover above grasp point, align yaw if available
    yaw = s.object_yaw
    print("hover above grasp")
    robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1.0,
                 target_yaw=yaw, step_clip=0.8*u)

    # Phase 2: slow descent to grasp point
    print("descend to grasp")
    robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                 target_yaw=yaw, step_clip=0.3*u)

    # Phase 3: close
    print("close jaws")
    grip = robo.set_gripper(True, steps=4)
    print("  jaw_final=%.3f blocked=%s" % (grip.jaw_opening_final, grip.jaws_blocked))

    # Phase 4: lift
    print("lift")
    robo.move_to([g[0], g[1], high], gripper=-1.0)

    st = robo.state()
    print("after lift holding=%s" % (st.holding,))

    if not st.holding and st.steps_left > 20:
        # One retry
        print("retry grasp")
        robo.set_gripper(False, steps=4)
        s2 = robo.state()
        g2 = s2.grasp_point
        yaw2 = s2.object_yaw
        robo.move_to([g2[0], g2[1], g2[2] + 2.5*u], gripper=1.0,
                     target_yaw=yaw2, step_clip=0.8*u)
        robo.move_to([g2[0], g2[1], g2[2]], gripper=1.0,
                     target_yaw=yaw2, step_clip=0.3*u)
        robo.set_gripper(True, steps=4)
        high = g2[2] + 3.5*u
        robo.move_to([g2[0], g2[1], high], gripper=-1.0)
        st = robo.state()
        print("after retry lift holding=%s" % (st.holding,))

    # Phase 5: translate high to goal xy
    print("translate high")
    robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8*u)

    # Phase 6: descend to goal
    print("descend to goal")
    robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4*u)

    # Phase 7: release
    print("release")
    robo.set_gripper(False, steps=4)
    print("done, final step=%d dist=%.4f" % (robo.state().step, robo.state().goal_dist))
