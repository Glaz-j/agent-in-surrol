import math

def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start step=%d steps_left=%d tip=%s" % (s.step, s.steps_left, s.tip_pos))

    g = s.grasp_point
    d = s.desired_goal
    yaw = s.object_yaw

    if g is None:
        # pure reach
        try:
            robo.move_to(list(d), gripper=1.0, target_yaw=yaw, step_clip=0.8*u)
        except BaseException:
            return
        return

    print("grasp_point=%s desired_goal=%s yaw=%s" % (g, d, yaw))

    try:
        # 1. hover above grasp point
        robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8*u)
        if robo.done:
            return

        # 2. slow descent to grasp point
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3*u)
        if robo.done:
            return

        # 3. close
        grip = robo.set_gripper(True, steps=5)
        print("closed jaw_start=%.3f jaw_final=%.3f blocked=%s" % (
            grip.jaw_opening_start, grip.jaw_opening_final, grip.jaws_blocked))
        if robo.done:
            return

        init_holding_ok = grip.jaw_opening_final > 0.05

        # 4. lift
        high = g[2] + 3.5*u
        robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.4*u)
        if robo.done:
            return

        st = robo.state()
        print("after lift holding=%s step=%d" % (st.holding, st.step))

        if not st.holding:
            # one retry if we had a plausible grasp
            if init_holding_ok and st.steps_left > 20:
                print("retry grasp")
                robo.set_gripper(False, steps=4)
                robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1.0,
                             target_yaw=yaw, step_clip=0.8*u)
                robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                             target_yaw=yaw, step_clip=0.3*u)
                robo.set_gripper(True, steps=5)
                robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.4*u)
                st = robo.state()
                print("after retry lift holding=%s step=%d steps_left=%d" % (
                    st.holding, st.step, st.steps_left))
                if not st.holding:
                    print("grasp failed, giving up")
                    return
            else:
                print("grasp failed, giving up")
                return

        # 5. translate high to goal xy
        robo.move_to([d[0], d[1], high], gripper=-1.0, step_clip=0.8*u)
        if robo.done:
            return

        # 6. descend
        robo.move_to([d[0], d[1], d[2]], gripper=-1.0, step_clip=0.4*u)
        if robo.done:
            return

        # 7. release
        robo.set_gripper(False, steps=4)
        print("done step=%d goal_dist=%.4f" % (
            robo.state().step, robo.state().goal_dist))
    except BaseException:
        return
