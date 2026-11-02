def run(robo):
    def _s():
        return robo.state()

    s = _s()
    u = 0.01 * s.world_scale
    print("init tip=%s grasp=%s desired=%s steps_left=%d" % (
        s.tip_pos, s.grasp_point, s.desired_goal, s.steps_left))

    # Pure reach task fallback
    if s.grasp_point is None:
        dg = s.desired_goal
        m = robo.move_to(list(dg), gripper=1.0, step_clip=0.8 * u)
        print("reach moved:", m.reached, m.final_dist)
        if not m.reached:
            robo.move_to(list(dg), gripper=1.0, step_clip=0.3 * u)
        return

    def do_grasp(state):
        g = state.grasp_point
        yaw = state.object_yaw
        # Hover above grasp point, turn jaws to object yaw
        hover = [g[0], g[1], g[2] + 2.5 * u]
        m1 = robo.move_to(hover, gripper=1.0, target_yaw=yaw, step_clip=0.8 * u)
        print("hover:", m1.reached, m1.final_dist, "yaw_ok=", m1.yaw_reached)
        # Slow descent onto the grasp point
        m2 = robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                          target_yaw=yaw, step_clip=0.3 * u)
        print("descend:", m2.reached, m2.final_dist)
        # Close jaws
        gr = robo.set_gripper(True, steps=4)
        print("close: jaw_final=%.3f blocked=%s" % (
            gr.jaw_opening_final, gr.jaws_blocked))
        # Lift with gripper held closed
        lift_z = g[2] + 3.5 * u
        m3 = robo.move_to([g[0], g[1], lift_z], gripper=-1.0)
        print("lift:", m3.reached)
        return _s()

    st = do_grasp(s)

    # Retry if needed and enough steps remain
    if not st.holding and st.steps_left > 20:
        print("retry grasp, steps_left=%d" % st.steps_left)
        robo.set_gripper(False, steps=3)
        st = do_grasp(_s())

    if not st.holding:
        print("grasp failed, holding=False")
        return

    print("holding=True, transporting")

    g = st.grasp_point if st.grasp_point is not None else st.tip_pos
    dg = st.desired_goal
    high = max(g[2], dg[2]) + 3.5 * u

    # Translate at height above grasp
    m4 = robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    print("translate:", m4.reached, m4.final_dist)

    # Descend to goal
    m5 = robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    print("descend_goal:", m5.reached, m5.final_dist)

    # Release
    robo.set_gripper(False, steps=4)
    print("released, done")
