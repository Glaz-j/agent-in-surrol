def run(robo):
    def u_of(s):
        return 0.01 * s.world_scale

    s = robo.state()
    u = u_of(s)
    print("start", s.step, "left", s.steps_left, "tip", s.tip_pos,
          "grasp", s.grasp_point, "goal", s.desired_goal,
          "obj_yaw", s.object_yaw, "holding", s.holding)

    if s.terminated:
        return

    # ---------- pure reach ----------
    if s.grasp_point is None:
        dg = s.desired_goal
        robo.move_to([dg[0], dg[1], dg[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0, step_clip=0.3 * u)
        return

    # ---------- grasp / carry ----------
    try:
        g = list(s.grasp_point)
        yaw = s.object_yaw

        # hover + turn
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u)
        print("hover done", robo.state().step, "hold", robo.state().holding)

        # slow descent
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3 * u)
        print("descend done", robo.state().step)

        # close
        robo.set_gripper(True, steps=4)
        print("closed", robo.state().step, "holding", robo.state().holding)

        # lift
        high = g[2] + 3.5 * u
        robo.move_to([g[0], g[1], high], gripper=-1.0)
        st = robo.state()
        print("lift done", st.step, "holding", st.holding)

        if not st.holding:
            # one retry
            if st.steps_left < 12:
                print("no budget for retry")
                return
            robo.set_gripper(False, steps=3)
            robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                         target_yaw=yaw, step_clip=0.8 * u)
            robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                         target_yaw=yaw, step_clip=0.3 * u)
            robo.set_gripper(True, steps=4)
            robo.move_to([g[0], g[1], high], gripper=-1.0)
            st = robo.state()
            print("retry lift", st.step, "holding", st.holding)
            if not st.holding:
                return

        # transport to goal
        dg = robo.state().desired_goal
        robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
        print("translate done", robo.state().step)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
        print("final descend", robo.state().step, "goal_dist", robo.state().goal_dist)
        robo.set_gripper(False, steps=4)
        print("released", robo.state().step, "success", robo.state().success)

    except BaseException as e:
        # EpisodeFinished or ToolError: stop cleanly
        print("stopped:", type(e).__name__, e)
        return
