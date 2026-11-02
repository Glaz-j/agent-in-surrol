def run(robo):
    import math
    try:
        _run(robo)
    except BaseException:
        return


def _run(robo):
    st = robo.state()
    u = 0.01 * st.world_scale
    g = st.grasp_point
    yaw = st.object_yaw
    dg = st.desired_goal

    print("start tip=%s grasp=%s goal=%s yaw=%.3f steps_left=%d"
          % (st.tip_pos, g, dg, yaw if yaw is not None else 0.0, st.steps_left))

    if g is None:
        # pure reach task
        robo.move_to([dg[0], dg[1], dg[2] + 2.5 * u], gripper=1.0,
                     step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0, step_clip=0.4 * u)
        return

    high = g[2] + 3.5 * u

    def do_grasp():
        # hover
        m = robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                         target_yaw=yaw, step_clip=0.8 * u)
        print("hover reached=%s dist=%.4f steps_used=%d"
              % (m.reached, m.final_dist, m.steps_used))
        if robo.done:
            return None
        # slow descent
        m = robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                         target_yaw=yaw, step_clip=0.3 * u, tol=0.1 * u,
                         max_steps=15)
        print("descent reached=%s dist=%.4f steps_used=%d"
              % (m.reached, m.final_dist, m.steps_used))
        if robo.done:
            return None
        # close
        gr = robo.set_gripper(True, steps=4)
        print("close jaw_final=%.3f blocked=%s constraint=%s"
              % (gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint))
        if robo.done:
            return None
        # lift
        m = robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.4 * u)
        print("lift reached=%s steps_used=%d" % (m.reached, m.steps_used))
        holding = robo.state().holding
        print("holding=%s" % holding)
        return holding

    holding = do_grasp()
    if holding is None:
        return

    if not holding:
        # one retry
        print("grasp missed, retrying")
        if robo.state().steps_left < 20:
            print("not enough steps, giving up")
            return
        robo.set_gripper(False, steps=4)
        # go back down to grasp
        robo.move_to([g[0], g[1], g[2] + 1.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u)
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3 * u, tol=0.1 * u,
                     max_steps=12)
        gr = robo.set_gripper(True, steps=4)
        print("retry close jaw_final=%.3f" % gr.jaw_opening_final)
        m = robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.4 * u)
        holding = robo.state().holding
        print("retry holding=%s" % holding)
        if not holding or robo.done:
            return

    # transport high
    print("transport to goal")
    m = robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    print("translate reached=%s steps_used=%d" % (m.reached, m.steps_used))
    if robo.done:
        return
    # descend
    m = robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    print("descend reached=%s dist=%.4f" % (m.reached, m.final_dist))
    if robo.done:
        return
    # release
    robo.set_gripper(False, steps=4)
    print("released, goal_dist=%.4f" % robo.state().goal_dist)
