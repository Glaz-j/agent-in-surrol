def run(robo):
    try:
        s = robo.state()
        u = 0.01 * s.world_scale

        g = s.grasp_point
        if g is None:
            # Pure reach task: drive tip to the desired goal.
            dg = s.desired_goal
            robo.move_to(list(dg), gripper=1.0, step_clip=0.8 * u)
            return

        gx, gy, gz = g
        high = gz + 3.5 * u
        dg = s.desired_goal
        dx, dy, dz = dg

        # Phase 1: hover above grasp point and align yaw with object.
        print("phase1: hover+turn")
        robo.move_to([gx, gy, gz + 2.5 * u], gripper=1.0,
                     target_yaw=s.object_yaw, step_clip=0.8 * u)

        # Phase 2: slow descent to the grasp point.
        print("phase2: descend")
        robo.move_to([gx, gy, gz], gripper=1.0,
                     target_yaw=s.object_yaw, step_clip=0.3 * u)

        # Phase 3: close and lift.
        print("phase3: close")
        robo.set_gripper(True, steps=4)
        print("phase3: lift")
        robo.move_to([gx, gy, high], gripper=-1.0)

        s2 = robo.state()
        if not s2.holding:
            # One retry if budget permits.
            print("phase3: missed, retry")
            if s2.steps_left < 20:
                return
            robo.set_gripper(False, steps=3)
            robo.move_to([gx, gy, gz + 2.5 * u], gripper=1.0,
                         target_yaw=s2.object_yaw, step_clip=0.8 * u)
            robo.move_to([gx, gy, gz], gripper=1.0,
                         target_yaw=s2.object_yaw, step_clip=0.3 * u)
            robo.set_gripper(True, steps=4)
            robo.move_to([gx, gy, high], gripper=-1.0)
            s2 = robo.state()
            if not s2.holding:
                print("phase3: retry failed")
                return

        # Phase 4: translate high to above goal.
        print("phase4: translate")
        robo.move_to([dx, dy, high], gripper=-1.0, step_clip=0.8 * u)

        # Phase 5: descend to goal.
        print("phase5: descend to goal")
        robo.move_to([dx, dy, dz], gripper=-1.0, step_clip=0.4 * u)

        # Phase 6: release.
        print("phase6: release")
        robo.set_gripper(False, steps=4)
        print("done")
    except BaseException:
        # EpisodeFinished or any other terminal condition.
        return
