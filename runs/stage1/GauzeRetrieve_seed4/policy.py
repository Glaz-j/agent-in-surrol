def run(robo):
    import math

    st = robo.state()
    u = 0.01 * st.world_scale
    print("start step", st.step, "left", st.steps_left,
          "tip", st.tip_pos, "grasp", st.grasp_point, "goal", st.desired_goal,
          "yaw", st.object_yaw, "holding", st.holding)

    g = st.grasp_point
    d = st.desired_goal
    yaw = st.object_yaw if st.object_yaw is not None else st.tip_euler[2]

    if g is None:
        # pure reach
        robo.move_to([d[0], d[1], d[2] + 2.0 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([d[0], d[1], d[2]], gripper=1.0, step_clip=0.3 * u)
        return

    high = g[2] + 3.5 * u

    def grasp_attempt():
        # hover above grasp point, aligned
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u, max_steps=12)
        # slow descent
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     step_clip=0.3 * u, max_steps=10)
        # close
        robo.set_gripper(True, steps=4)
        # lift
        robo.move_to([g[0], g[1], high], gripper=-1.0, max_steps=10)
        return robo.state().holding

    held = grasp_attempt()
    print("after first attempt holding=", held, "steps_left", robo.state().steps_left)

    if not held:
        s = robo.state()
        if s.steps_left < 16:
            print("not enough steps to retry, giving up")
            return
        # retry: go back up, reopen, redo
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u, max_steps=10)
        robo.set_gripper(False, steps=3)
        held = grasp_attempt()
        print("after retry holding=", held, "steps_left", robo.state().steps_left)
        if not held:
            return

    # transport
    s = robo.state()
    print("transporting; steps_left", s.steps_left)
    robo.move_to([d[0], d[1], high], gripper=-1.0, step_clip=0.8 * u, max_steps=20)
    robo.move_to([d[0], d[1], d[2]], gripper=-1.0, step_clip=0.4 * u, max_steps=15)
    robo.set_gripper(False, steps=4)
    print("done, goal_dist", robo.state().goal_dist, "success", robo.state().success)
