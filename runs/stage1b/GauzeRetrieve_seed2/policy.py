def run(robo):
    try:
        s = robo.state()
        u = 0.01 * s.world_scale
        g = s.grasp_point
        d = s.desired_goal
        print("start step=%d tip=%s grasp=%s goal=%s" % (s.step, s.tip_pos, g, d))

        if g is None:
            # pure reach
            robo.move_to(list(d), gripper=1.0, step_clip=0.8 * u)
            return

        high = g[2] + 3.5 * u
        obj_yaw = s.object_yaw

        # Phase 1: hover above grasp point and turn
        print("hover")
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=obj_yaw, step_clip=0.8 * u)

        # Phase 2: slow descent to grasp point
        print("descend")
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=obj_yaw, step_clip=0.3 * u)

        # Phase 3: close jaws
        print("close")
        grip = robo.set_gripper(True, steps=4)
        print("jaw_final=%.3f blocked=%s" % (grip.jaw_opening_final, grip.jaws_blocked))

        # Phase 4: lift
        print("lift")
        robo.move_to([g[0], g[1], high], gripper=-1.0)

        st = robo.state()
        print("holding=%s step=%d" % (st.holding, st.step))

        if not st.holding:
            # one retry
            if st.steps_left < 20:
                print("no holding, low budget, abort")
                return
            print("retry grasp")
            robo.set_gripper(False, steps=3)
            st = robo.state()
            g2 = st.grasp_point
            # re-read current grasp point (object may have shifted slightly)
            if g2 is not None:
                g = g2
                high = g[2] + 3.5 * u
            robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                         target_yaw=st.object_yaw, step_clip=0.8 * u)
            robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                         target_yaw=st.object_yaw, step_clip=0.3 * u)
            robo.set_gripper(True, steps=4)
            robo.move_to([g[0], g[1], high], gripper=-1.0)
            st = robo.state()
            print("holding after retry=%s" % st.holding)

        # Phase 5: translate high to goal xy
        print("transport")
        robo.move_to([d[0], d[1], high], gripper=-1.0, step_clip=0.8 * u)

        # Phase 6: descend to goal
        print("place")
        robo.move_to([d[0], d[1], d[2]], gripper=-1.0, step_clip=0.4 * u)

        # Phase 7: release
        print("release")
        robo.set_gripper(False, steps=4)
        print("done, dist=%s" % robo.state().goal_dist)
    except BaseException as e:
        # EpisodeFinished or anything else: just return
        print("episode end: %r" % (e,))
        return
