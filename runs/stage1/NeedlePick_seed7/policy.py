def run(robo):
    import math

    st = robo.state()
    u = 0.01 * st.world_scale
    print("start tip", st.tip_pos, "grasp", st.grasp_point,
          "goal", st.desired_goal, "steps_left", st.steps_left)

    g = st.grasp_point
    d = st.desired_goal

    if g is None:
        # pure reach task
        try:
            robo.move_to([d[0], d[1], d[2] + 2.5 * u], gripper=1.0,
                         step_clip=0.8 * u, max_steps=20)
            robo.move_to([d[0], d[1], d[2]], gripper=1.0,
                         step_clip=0.3 * u, max_steps=20)
        except BaseException:
            return
        return

    yaw = st.object_yaw
    high = g[2] + 3.5 * u

    def do_grasp():
        # hover above grasp point
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u, max_steps=12)
        # slow descent to grasp point
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3 * u, max_steps=12)
        gr = robo.set_gripper(True, steps=4)
        print("grip final jaw", gr.jaw_opening_final, "blocked", gr.jaws_blocked)
        # lift
        robo.move_to([g[0], g[1], high], gripper=-1.0,
                     step_clip=0.4 * u, max_steps=10)
        return robo.state().holding

    try:
        holding = do_grasp()
        print("holding after lift:", holding)

        if not holding:
            # one retry
            print("retry grasp")
            robo.set_gripper(False, steps=3)
            holding = do_grasp()
            print("holding after retry:", holding)

        if not holding:
            print("grasp failed, giving up")
            return

        # transport high then descend
        robo.move_to([d[0], d[1], high], gripper=-1.0,
                     step_clip=0.8 * u, max_steps=15)
        robo.move_to([d[0], d[1], d[2]], gripper=-1.0,
                     step_clip=0.4 * u, max_steps=12)
        robo.set_gripper(False, steps=4)
        print("done, goal_dist", robo.state().goal_dist)
    except BaseException:
        return
