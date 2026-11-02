def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip", s.tip_pos, "steps_left", s.steps_left)

    try:
        # Pure reach task: no grasp point
        if s.grasp_point is None:
            dg = s.desired_goal
            robo.move_to([dg[0], dg[1], dg[2] + 2.0 * u], gripper=1.0, step_clip=0.8 * u)
            robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0, step_clip=0.3 * u)
            print("reach done, terminated", robo.state().terminated)
            return

        g = s.grasp_point
        dg = s.desired_goal
        yaw = s.object_yaw

        # Hover and turn
        print("hover+turns")
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u)
        # Slow descent
        print("descend")
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3 * u)
        # Close
        print("close")
        robo.set_gripper(True, steps=4)
        # Lift
        high = g[2] + 3.5 * u
        robo.move_to([g[0], g[1], high], gripper=-1.0)
        st = robo.state()
        print("after lift holding", st.holding, "jaw", st.jaw_opening)

        if not st.holding and st.steps_left > 20:
            # one retry
            print("retry grasp")
            robo.set_gripper(False, steps=4)
            robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                         target_yaw=yaw, step_clip=0.8 * u)
            robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                         target_yaw=yaw, step_clip=0.3 * u)
            robo.set_gripper(True, steps=4)
            robo.move_to([g[0], g[1], high], gripper=-1.0)
            st = robo.state()
            print("after retry hold", st.holding)

        # Translate high
        print("translate")
        robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
        # Descend
        print("descend to goal")
        robo.move_to([dg[0], dg[1], dg[2] + 2.0 * u], gripper=-1.0, step_clip=0.4 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.3 * u)
        # Release
        print("release")
        robo.set_gripper(False, steps=4)
        print("done, success", robo.state().success)
    except BaseException as e:
        # EpisodeFinished or anything else
        print("ending:", type(e).__name__)
        return
