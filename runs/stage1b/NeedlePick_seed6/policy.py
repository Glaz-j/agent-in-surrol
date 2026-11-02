import math


def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start step=%d steps_left=%d tip=%s" % (s.step, s.steps_left, s.tip_pos))

    g = s.grasp_point
    dg = s.desired_goal

    def lift_and_check(target_xyz):
        robo.move_to(list(target_xyz), gripper=-1.0, step_clip=0.4 * u)
        ss = robo.state()
        return ss.holding

    if g is None:
        # reach task fallback
        r = robo.move_to(list(dg), gripper=1.0, step_clip=0.8 * u)
        print("reach reached=%s dist=%.4f" % (r.reached, r.final_dist))
        return

    yaw = s.object_yaw
    high = g[2] + 3.5 * u

    def attempt():
        # Phase 1: hover above grasp point and turn to align
        print("hover")
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u)
        # Phase 2: slow descent to grasp point
        print("descend")
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3 * u)
        # Phase 3: close
        print("close")
        grip = robo.set_gripper(True, steps=4)
        print("jaw_final=%.3f blocked=%s" % (grip.jaw_opening_final, grip.jaws_blocked))
        # Phase 4: lift
        print("lift")
        robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.4 * u)
        ss = robo.state()
        return ss.holding

    holding = attempt()
    print("after lift holding=%s" % holding)

    if not holding:
        ss = robo.state()
        if ss.steps_left >= 20 and not ss.terminated:
            print("retry grasp")
            # reopen and re-hover; move away first to allow re-approach
            try:
                robo.set_gripper(False, steps=3)
                robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                             target_yaw=yaw, step_clip=0.8 * u)
                holding = attempt()
                print("retry holding=%s" % holding)
            except BaseException:
                return
        else:
            print("no budget for retry")
            return

    if not holding:
        return

    # Phase 5: translate high to above goal
    print("translate")
    robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    # Phase 6: descend to goal
    print("descend to goal")
    robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    # Phase 7: release
    print("release")
    robo.set_gripper(False, steps=4)
    print("done goal_dist check")
