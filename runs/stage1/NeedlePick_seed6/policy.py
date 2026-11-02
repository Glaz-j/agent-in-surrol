def run(robo):
    import math

    st = robo.state()
    u = 0.01 * st.world_scale
    print("start", st.tip_pos, "grasp", st.grasp_point, "goal", st.desired_goal,
          "steps_left", st.steps_left)

    g = st.grasp_point
    dg = st.desired_goal
    yaw = st.object_yaw if st.object_yaw is not None else st.tip_euler[2]

    if g is None:
        # pure reach
        robo.move_to(list(dg), gripper=1.0, step_clip=0.8 * u)
        return

    # Plan: hover above, descend, close, lift, translate high, descend, release
    hover_z = g[2] + 2.5 * u
    high_z = g[2] + 3.5 * u

    # 1. hover above grasp point, aligned yaw
    r = robo.move_to([g[0], g[1], hover_z], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u, max_steps=15)
    print("hover", r.reached, r.final_dist, "steps", r.steps_used, "left", robo.state().steps_left)
    if robo.done:
        return

    # 2. slow descent to grasp point (exact, never below)
    r = robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     step_clip=0.3 * u, max_steps=10)
    print("descend", r.reached, r.final_dist, "steps", r.steps_used, "left", robo.state().steps_left)
    if robo.done:
        return

    # 3. close jaws
    grip = robo.set_gripper(True, steps=4)
    print("close jaw_final", grip.jaw_opening_final, "blocked", grip.jaws_blocked,
          "left", robo.state().steps_left)
    if robo.done:
        return

    # 4. lift straight up holding gripper closed
    r = robo.move_to([g[0], g[1], high_z], gripper=-1.0, max_steps=8)
    st2 = robo.state()
    print("lift", r.reached, r.final_dist, "holding", st2.holding,
          "steps", r.steps_used, "left", st2.steps_left)
    if robo.done:
        return

    if not st2.holding:
        # one retry: reopen, descend, close, lift
        print("grasp missed, retry")
        if st2.steps_left < 14:
            print("not enough steps for retry")
            return
        robo.set_gripper(False, steps=2)
        robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3 * u, max_steps=8)
        robo.set_gripper(True, steps=4)
        r = robo.move_to([g[0], g[1], high_z], gripper=-1.0, max_steps=8)
        st2 = robo.state()
        print("retry lift holding", st2.holding, "left", st2.steps_left)
        if robo.done:
            return
        if not st2.holding:
            print("retry failed, giving up")
            return

    # 5. translate at height to above goal
    r = robo.move_to([dg[0], dg[1], high_z], gripper=-1.0,
                     step_clip=0.8 * u, max_steps=20)
    print("translate", r.reached, r.final_dist, "steps", r.steps_used,
          "left", robo.state().steps_left)
    if robo.done:
        return

    # 6. descend to goal
    r = robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0,
                     step_clip=0.4 * u, max_steps=12)
    print("descend_goal", r.reached, r.final_dist, "left", robo.state().steps_left)
    if robo.done:
        return

    # 7. release
    robo.set_gripper(False, steps=4)
    print("release, done. success", robo.state().success)
