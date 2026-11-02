import math

def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start step", s.step, "steps_left", s.steps_left)

    # Pure reach task if no grasp point
    if s.grasp_point is None:
        dg = s.desired_goal
        robo.move_to([dg[0], dg[1], dg[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0, step_clip=0.3 * u)
        return

    g = s.grasp_point
    dg = s.desired_goal
    oy = s.object_yaw if s.object_yaw is not None else 0.0
    high = g[2] + 3.5 * u

    def attempt():
        # hover + turn
        m = robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                         target_yaw=oy, step_clip=0.8 * u)
        # slow descent
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=oy, step_clip=0.3 * u)
        grip = robo.set_gripper(True, steps=4)
        print("closed jaws:", grip.jaw_opening_final, "blocked:", grip.jaws_blocked)
        # lift
        robo.move_to([g[0], g[1], g[2] + 3.5 * u], gripper=-1.0)
        return robo.state().holding

    hold = attempt()
    print("holding after lift:", hold, "step", robo.state().step)

    if not hold:
        # one retry
        s2 = robo.state()
        if s2.steps_left < 20:
            print("not enough steps to retry")
            return
        robo.set_gripper(False, steps=3)
        hold = attempt()
        print("holding after retry:", hold, "step", robo.state().step)
        if not hold:
            return

    # transport: high translate, descend, release
    robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    robo.set_gripper(False, steps=4)
    print("done step", robo.state().step, "success", robo.state().success)
